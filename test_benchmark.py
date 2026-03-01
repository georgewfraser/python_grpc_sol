from concurrent import futures
import random

import grpc
import pytest

from generated import push_pb2
from generated import push_pb2_grpc
from server import SinkService


OPTIONS = [
    ("grpc.max_receive_message_length", 50 * 1024 * 1024),
    ("grpc.max_send_message_length", 50 * 1024 * 1024),
]


def build_messages(
    min_len: int,
    max_len: int,
    seed: int,
    records_per_rpc: int = 1,
) -> list[tuple[push_pb2.RecordList, int]]:
    rng = random.Random(seed)
    messages: list[tuple[push_pb2.RecordList, int]] = []
    for length in range(min_len, max_len + 1):
        values = [rng.randint(0, 1_000_000) for _ in range(length)]
        record = push_pb2.IntList(values=values)
        msg = push_pb2.RecordList(records=[record] * records_per_rpc)
        messages.append((msg, msg.ByteSize()))
    return messages


@pytest.fixture(scope="module")
def server_target() -> str:
    grpc_server = grpc.server(futures.ThreadPoolExecutor(max_workers=8), options=OPTIONS)
    push_pb2_grpc.add_SinkServicer_to_server(SinkService(), grpc_server)
    port = grpc_server.add_insecure_port("127.0.0.1:0")
    grpc_server.start()
    yield f"127.0.0.1:{port}"
    grpc_server.stop(grace=0).wait()


@pytest.fixture
def sink_stub(server_target: str) -> push_pb2_grpc.SinkStub:
    with grpc.insecure_channel(server_target, options=OPTIONS) as channel:
        yield push_pb2_grpc.SinkStub(channel)


@pytest.mark.parametrize("records_per_rpc", [1, 10, 100, 1000, 10000])
def test_push_throughput(benchmark, sink_stub: push_pb2_grpc.SinkStub, records_per_rpc: int) -> None:
    messages = build_messages(10, 100, seed=42, records_per_rpc=records_per_rpc)
    selector = random.Random(43)
    average_payload_bytes = sum(size for _, size in messages) / len(messages)

    def push_one() -> None:
        message, _ = messages[selector.randrange(len(messages))]
        sink_stub.Push(message)

    benchmark(push_one)

    ops_per_second = benchmark.stats.stats.ops
    mb_per_second = (ops_per_second * average_payload_bytes) / 1_000_000
    records_per_second = ops_per_second * records_per_rpc
    benchmark.extra_info["mb_per_s"] = round(mb_per_second, 3)
    benchmark.extra_info["records_per_s"] = round(records_per_second, 1)
    print(
        f"records_per_rpc={records_per_rpc} "
        f"mb_per_s={mb_per_second:.3f} "
        f"records_per_s={records_per_second:.1f}"
    )
