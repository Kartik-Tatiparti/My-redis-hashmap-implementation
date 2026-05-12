# HashMap Implementation Version Log

## Version 0.1.0 (Initial Release) - 2025-05-11

### Overview
Initial implementation of a Redis-like in-memory key-value store using a custom hashmap with collision handling via doubly linked lists.

### Features Implemented

#### Core HashMap Functionality
- **Basic Operations**: `put()`, `get()`, `delete()`
- **Collision Handling**: Doubly linked list chaining
- **Load Factor Tracking**: Automatic calculation and monitoring
- **Key Validation**: String-only keys with 100-byte size limit
- **Memory Management**: Proper pointer cleanup on deletion

#### Data Structures
- **Node Class**: Doubly linked list nodes with key-value storage
- **FindResult**: Lazy-coder friendly search result wrapper
- **RedisStore**: Singleton-style class with class methods

#### Performance & Monitoring
- **Comprehensive Benchmarking**: Configurable user simulation
- **Metrics Tracking**: 15+ performance and system metrics
- **Result Persistence**: CSV and JSON export
- **Detailed Logging**: Per-run timestamped log files
- **Version Tracking**: Implementation version in all results

### Technical Specifications
- **Array Size**: 8 buckets (fixed, no auto-resizing yet)
- **Load Factor Threshold**: 0.7 (resize logic placeholder)
- **Key Size Limit**: 100 bytes UTF-8 encoded
- **Collision Strategy**: Separate chaining with doubly linked lists
- **Memory Model**: Manual pointer management for GC assistance

### Benchmark Scenarios
1. **Light Load**: 100 users, 50 ops/user, 80% reads
2. **Medium Load**: 500 users, 100 ops/user, 70% reads  
3. **Heavy Load**: 1000 users, 200 ops/user, 60% reads

### Performance Metrics Tracked
- Operations per second, latency percentiles
- Memory usage, collision rates, load factors
- Success/failure rates, items stored
- Storage efficiency, array utilization

### Known Limitations
- **Fixed Array Size**: No dynamic resizing implemented
- **No Persistence**: In-memory only
- **Single Threaded**: No concurrency support
- **Basic Error Handling**: Limited edge case coverage

### Files Structure
```
├── main.py              # Core HashMap implementation
├── benchmark.py         # Performance testing suite
├── VERSION.md          # This version log
├── logs/               # Timestamped benchmark logs
├── benchmark_results.csv   # Performance data export
└── benchmark_results.json  # Structured results export
```

### Next Version Goals
- Dynamic array resizing when load factor > 0.7
- Performance optimizations based on baseline metrics
- Enhanced error handling and edge cases
- Memory usage optimizations
- Thread safety considerations

---

**Baseline Performance Target**: Establish performance benchmarks for future optimization comparison.

## Version 0.1.1 (First Release) - 2025-05-11
Added array resizing
