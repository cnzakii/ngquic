import queue
import subprocess
import sys
import sysconfig
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from support.network import ALPN, CLIENT_ADDR, SERVER_ADDR, Network

from ngquic import (
    Endpoint,
    EndpointConfig,
    HandshakeCompleted,
    Incoming,
    Misrouted,
    SessionTicketReceived,
    StreamDataReceived,
)

PAYLOAD = bytes(range(256)) * 1024


def _echo(connection, event):
    if isinstance(event, StreamDataReceived) and not connection.is_client:
        connection.send_stream_data(
            event.stream_id, event.data, end_stream=event.end_stream
        )


def _transfer(server_tls, client_tls) -> bytes:
    network = Network(server_tls, client_tls, on_event=_echo)
    client = network.connect()
    network.run(lambda: network.events_of(client, HandshakeCompleted))
    stream_id = client.open_stream()
    client.send_stream_data(stream_id, PAYLOAD, end_stream=True)
    network.run(
        lambda: any(
            event.end_stream for event in network.events_of(client, StreamDataReceived)
        )
    )
    return b"".join(
        event.data for event in network.events_of(client, StreamDataReceived)
    )


def test_endpoints_in_separate_threads_share_tls_contexts(server_tls, client_tls):
    with ThreadPoolExecutor(8) as pool:
        echoes = list(pool.map(lambda _: _transfer(server_tls, client_tls), range(16)))

    assert echoes == [PAYLOAD] * 16


def _resume(server_tls, client_tls, ticket) -> list:
    network = Network(server_tls, client_tls)
    client = network.connect(session_ticket=ticket)
    client.send_stream_data(client.open_stream(), b"early", end_stream=True)
    network.run(lambda: network.events_of(client, HandshakeCompleted))
    return network.events_of(client, HandshakeCompleted)


def test_a_ticket_issued_on_one_thread_resumes_with_0rtt_on_others(
    server_tls, client_tls
):
    server_tls.early_data = True
    network = Network(server_tls, client_tls)
    first = network.connect()
    network.run(lambda: network.events_of(first, SessionTicketReceived))
    ticket = network.events_of(first, SessionTicketReceived)[0].ticket

    with ThreadPoolExecutor(8) as pool:
        resumed = list(
            pool.map(lambda _: _resume(server_tls, client_tls, ticket), range(16))
        )

    assert resumed == [[HandshakeCompleted(ALPN, True, True)]] * 16


def _take(source, connections):
    """The next item of ``source``, or ``()`` once a connection's timer is due."""
    timers = [
        timer
        for connection in connections
        if (timer := connection.get_timer()) is not None
    ]
    wait = max(0.0, min(timers) - time.monotonic()) if timers else 5.0
    try:
        return source.get(timeout=wait)
    except queue.Empty:
        assert timers, "nothing arrived"
        return ()


def _drive(connections, on_event, send):
    """Fire the timers that are due, handle events and send what is queued."""
    now = time.monotonic()
    for connection in connections:
        timer = connection.get_timer()
        if timer is not None and timer <= now:
            connection.handle_timer(now)
        for event in connection.events():
            on_event(connection, event)
        for transmit in connection.datagrams_to_send(now):
            send(connection, transmit)


def _serve(endpoint, server_tls, inboxes, replies, served):
    """Drive one of the endpoints sharing an address on its own thread.

    It takes what arrives in its inbox, hands what another instance owns to
    that one's inbox, echoes stream data and puts what it sends in
    ``replies``.
    """
    connections = []

    def echo(connection, event):
        if isinstance(event, StreamDataReceived):
            served.add(endpoint.config.instance_id)
            connection.send_stream_data(
                event.stream_id, event.data, end_stream=event.end_stream
            )

    inbox = inboxes[endpoint.config.instance_id]
    while (datagram := _take(inbox, connections)) is not None:
        if datagram:
            data, remote_addr, local_addr, ecn = datagram
            result = endpoint.receive_datagram(
                data, remote_addr, time.monotonic(), local_addr=local_addr, ecn=ecn
            )
            if isinstance(result, Misrouted):
                inboxes[result.instance].put(
                    (result.data, result.remote_addr, result.local_addr, result.ecn)
                )
            elif isinstance(result, Incoming):
                connections.append(result.accept(tls=server_tls))
        _drive(connections, echo, lambda connection, transmit: replies.put(transmit))


def test_endpoints_on_separate_threads_hand_misrouted_datagrams_to_each_other(
    server_tls, client_tls
):
    secret = bytes(range(32))
    inboxes = [queue.Queue(), queue.Queue()]
    replies, served = queue.Queue(), set()
    threads = [
        threading.Thread(
            target=_serve,
            args=(
                Endpoint(SERVER_ADDR, EndpointConfig(secret=secret, instance_id=k)),
                server_tls,
                inboxes,
                replies,
                served,
            ),
        )
        for k in range(2)
    ]
    client_endpoint = Endpoint(CLIENT_ADDR)
    clients = [
        client_endpoint.connect(
            SERVER_ADDR, time.monotonic(), tls=client_tls, server_name="localhost"
        )
        for _ in range(2)
    ]
    echoes, ended = [b"", b""], set()

    def on_event(client, event):
        if isinstance(event, HandshakeCompleted):
            client.send_stream_data(
                client.open_stream(), PAYLOAD[:1024], end_stream=True
            )
        elif isinstance(event, StreamDataReceived):
            echoes[clients.index(client)] += event.data
            if event.end_stream:
                ended.add(client)

    def send(client, transmit):
        # An Initial starts a connection wherever it arrives; everything
        # later arrives at the other endpoint.
        owner = clients.index(client)
        first = owner if transmit.data[0] & 0xB0 == 0x80 else 1 - owner
        inboxes[first].put((transmit.data, CLIENT_ADDR, SERVER_ADDR, 0))

    for thread in threads:
        thread.start()
    try:
        _drive(clients, on_event, send)
        while len(ended) < 2:
            if reply := _take(replies, clients):
                client_endpoint.receive_datagram(
                    reply.data, SERVER_ADDR, time.monotonic()
                )
            _drive(clients, on_event, send)
    finally:
        for inbox in inboxes:
            inbox.put(None)
        for thread in threads:
            thread.join()

    assert echoes == [PAYLOAD[:1024]] * 2
    assert served == {0, 1}


@pytest.mark.skipif(
    not sysconfig.get_config_var("Py_GIL_DISABLED"),
    reason="free-threaded CPython only",
)
def test_importing_does_not_enable_the_gil():
    # A fresh interpreter: an extension the tests import (aioquic) may enable it.
    code = "import ngquic, ngquic.h3, sys; print(sys._is_gil_enabled())"
    result = subprocess.run(
        [sys.executable, "-W", "error", "-c", code],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout == "False\n"
