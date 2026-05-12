# Redis-Like HashMap Implementation

A high-performance, Redis-inspired in-memory key-value store with collision handling, dynamic resizing, and comprehensive benchmarking.

## Features

- **Core Operations**: `put()`, `get()`, `delete()` with string keys
- **Collision Handling**: Doubly-linked list chaining
- **Dynamic Resizing**: Auto-resize when load factor > 0.7
- **Performance Monitoring**: 25+ metrics tracked per benchmark
- **Comprehensive Testing**: 40+ unit tests covering all functionality

## Quick Start

```python
from main import RedisStore

# Basic usage
RedisStore.put('user:123', 'john_doe')
value = RedisStore.get('user:123')  # Returns 'john_doe'
RedisStore.delete('user:123')
```

## Benchmarking

```bash
# Activate virtual environment
source build_hashmap_env/bin/activate

# Run performance benchmarks
python3 benchmark.py

# Run test suite
python3 test_hashmap.py
```

## Architecture

- **Array Size**: Starts at 8, doubles when load factor exceeds 0.7
- **Collision Strategy**: Separate chaining with doubly-linked lists
- **Key Constraints**: String only, max 100 bytes UTF-8
- **Memory Management**: Manual pointer cleanup for efficiency

## Performance Metrics

Tracks 25+ metrics including:
- Operations per second, latency percentiles
- Memory usage, collision rates, load factors
- Batch operation timings (10-op batches)
- Success/failure rates, storage efficiency

## Version History

- **v0.1.1**: Added dynamic array resizing, improved CSV output
- **v0.1.0**: Initial implementation with basic CRUD and collision handling

## Testing

```bash
# Run all 40 tests
python3 test_hashmap.py

# Run specific test categories
python3 -m unittest test_hashmap.TestBasicOperations -v
python3 -m unittest test_hashmap.TestCollisionHandling -v
```

## Files

- `main.py` - Core hashmap implementation
- `benchmark.py` - Performance testing suite
- `test_hashmap.py` - Comprehensive test coverage
- `VERSION.md` - Detailed version changelog
- `benchmark_results.csv/json` - Performance data exports

## Requirements

- Python 3.8+
- psutil (for memory monitoring)

## License

MIT License