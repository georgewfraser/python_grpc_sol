from concurrent import futures
import argparse

import grpc

from generated import push_pb2
from generated import push_pb2_grpc


class SinkService(push_pb2_grpc.SinkServicer):
    def Push(self, request: push_pb2.RecordList, context: grpc.ServicerContext) -> push_pb2.Ack:
        _ = request
        return push_pb2.Ack()


def serve(bind: str, max_workers: int) -> None:
    options = [
        ("grpc.max_receive_message_length", 50 * 1024 * 1024),
        ("grpc.max_send_message_length", 50 * 1024 * 1024),
    ]
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers), options=options)
    push_pb2_grpc.add_SinkServicer_to_server(SinkService(), server)
    server.add_insecure_port(bind)
    server.start()
    print(f"gRPC discard server listening on {bind} (workers={max_workers})")
    server.wait_for_termination()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="gRPC discard server")
    parser.add_argument("--bind", default="127.0.0.1:50051", help="Address to bind to")
    parser.add_argument("--workers", type=int, default=8, help="Thread pool worker count")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    serve(args.bind, args.workers)
