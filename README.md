# Python gRPC Push Benchmark

This project benchmarks gRPC request throughput in Python using `uv`.

The benchmark:
- Uses a `Sink` gRPC service with `Push(RecordList) -> Ack`.
- Starts an in-process gRPC server that accepts requests and discards payloads.
- Sends `RecordList` payloads where each record is an `IntList` of random integers.
- Varies `records_per_rpc` across: `1, 10, 100, 1000, 10000`.
- Reports throughput as:
  - `mb_per_s` (serialized protobuf payload MB/s)
  - `records_per_s` (logical records/s)

## Project Files

- `proto/generated/push.proto`: protobuf and service definition.
- `generated/push_pb2.py`: generated protobuf messages.
- `generated/push_pb2_grpc.py`: generated gRPC stubs.
- `server.py`: discard server implementation.
- `test_benchmark.py`: pytest benchmark runner.

## Requirements

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)

## Setup

Install dependencies:

```bash
uv sync --dev
```

Regenerate protobuf/grpc code:

```bash
uv run python -m grpc_tools.protoc \
  -I./proto \
  --python_out=. \
  --grpc_python_out=. \
  ./proto/generated/push.proto
```

## Run Benchmark

```bash
uv run pytest test_benchmark.py --benchmark-only -q -s
```

The command prints lines like:

```text
records_per_rpc=100 mb_per_s=... records_per_s=...
```

and a `pytest-benchmark` summary table.

## Notes

- MB/s is computed from protobuf payload size (`RecordList.ByteSize()`), not raw network bytes.
- This benchmark is primarily useful for relative comparisons (code/config changes on same machine).
