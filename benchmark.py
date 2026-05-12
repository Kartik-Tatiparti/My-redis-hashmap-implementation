"""
Performance benchmarking module for RedisStore hashmap implementation.
Simulates real-world usage patterns to measure baseline metrics.
"""

import time
import random
import string
import statistics
import psutil
import os
import csv
import json
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from main import RedisStore, __version__


@dataclass
class BenchmarkConfig:
    """Configuration for benchmark tests."""
    num_users: int = 1000
    operations_per_user: int = 100
    read_write_ratio: float = 0.7  # 70% reads, 30% writes
    key_size_avg: int = 20  # Average key size in characters
    value_size_avg: int = 100  # Average value size in characters
    update_frequency: float = 0.2  # 20% chance to update existing key
    duration_seconds: Optional[int] = None  # If set, run for duration instead of op count


@dataclass
class BenchmarkResult:
    """Results from a benchmark run."""
    version: str
    timestamp: str
    test_name: str
    total_operations: int
    duration_seconds: float
    operations_per_second: float
    avg_operation_time_ms: float
    min_operation_time_ms: float
    max_operation_time_ms: float
    p95_operation_time_ms: float
    memory_usage_mb: float
    successful_operations: int
    failed_operations: int
    collision_rate: float
    final_load_factor: float
    items_stored: int
    # New metrics for random reads and writes
    avg_10_random_reads_ms: float
    avg_10_random_writes_ms: float
    total_read_batches: int
    total_write_batches: int
    # Config parameters for tracking
    num_users: int
    operations_per_user: int
    read_write_ratio: float
    update_frequency: float
    array_size: int


class RedisStoreBenchmark:
    """Benchmark suite for RedisStore performance testing."""
    
    def __init__(self, log_dir: str = "logs"):
        self.operation_times: List[float] = []
        self.successful_ops: int = 0
        self.failed_ops: int = 0
        self.keys_used: set = set()
        self.log_dir = log_dir
        self.logger = None
        
        # New tracking for batch operations
        self.read_batch_times: List[float] = []
        self.write_batch_times: List[float] = []
        self.current_read_batch: List[float] = []
        self.current_write_batch: List[float] = []
        
        # Create logs directory
        os.makedirs(log_dir, exist_ok=True)
    
    def setup_logger(self, test_name: str) -> logging.Logger:
        """Setup a logger for this benchmark run with timestamped log file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"{self.log_dir}/benchmark_{test_name}_{timestamp}.log"
        
        # Create logger
        logger = logging.getLogger(f"benchmark_{test_name}_{timestamp}")
        logger.setLevel(logging.INFO)
        
        # Clear any existing handlers
        logger.handlers.clear()
        
        # Create file handler
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        
        # Add only file handler (no console logging)
        logger.addHandler(file_handler)
        
        return logger
    
    def generate_key(self, size: int) -> str:
        """Generate a random key of specified size."""
        return ''.join(random.choices(string.ascii_letters + string.digits, k=size))
    
    def generate_value(self, size: int) -> str:
        """Generate a random value of specified size."""
        return ''.join(random.choices(string.ascii_letters + string.digits + ' ', k=size))
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    def calculate_collision_rate(self) -> float:
        """Calculate collision rate based on unique positions vs total keys."""
        if not self.keys_used:
            return 0.0
        
        positions = set()
        for key in self.keys_used:
            hash_index = RedisStore._gethashindex(key, RedisStore.array_size)
            positions.add(hash_index)
        
        return 1.0 - (len(positions) / len(self.keys_used))
    
    def process_batch_timing(self, operation_time: float, is_read: bool) -> None:
        """Process timing for batch operations (10 ops per batch)."""
        if is_read:
            self.current_read_batch.append(operation_time)
            if len(self.current_read_batch) >= 10:
                batch_total = sum(self.current_read_batch)
                self.read_batch_times.append(batch_total)
                self.current_read_batch = []
        else:
            self.current_write_batch.append(operation_time)
            if len(self.current_write_batch) >= 10:
                batch_total = sum(self.current_write_batch)
                self.write_batch_times.append(batch_total)
                self.current_write_batch = []
    
    def simulate_user_operations(self, config: BenchmarkConfig) -> None:
        """Simulate a single user's operations."""
        existing_keys = list(self.keys_used) if self.keys_used else []
        
        for _ in range(config.operations_per_user):
            operation_start = time.perf_counter()
            is_read_operation = False
            
            try:
                # Decide operation type
                if random.random() < config.read_write_ratio and existing_keys:
                    # Read operation
                    is_read_operation = True
                    key = random.choice(existing_keys)
                    RedisStore.get(key)
                else:
                    # Write operation
                    is_read_operation = False
                    if (existing_keys and 
                        random.random() < config.update_frequency and 
                        len(existing_keys) > 10):
                        # Update existing key
                        key = random.choice(existing_keys)
                    else:
                        # Create new key
                        key_size = max(1, int(random.gauss(config.key_size_avg, 5)))
                        key = self.generate_key(key_size)
                        self.keys_used.add(key)
                        existing_keys.append(key)
                    
                    value_size = max(1, int(random.gauss(config.value_size_avg, 20)))
                    value = self.generate_value(value_size)
                    RedisStore.put(key, value)
                
                self.successful_ops += 1
                
            except Exception as e:
                self.failed_ops += 1
                if self.logger:
                    self.logger.error(f"Operation failed: {e}")
                else:
                    print(f"Operation failed: {e}")
            
            operation_end = time.perf_counter()
            operation_time_ms = (operation_end - operation_start) * 1000  # Convert to ms
            self.operation_times.append(operation_time_ms)
            
            # Track batch timing
            self.process_batch_timing(operation_time_ms, is_read_operation)
    
    def save_results_to_csv(self, result: BenchmarkResult, filename: str = "benchmark_results.csv") -> None:
        """Save benchmark results to CSV file with consistent field ordering."""
        file_exists = os.path.exists(filename)
        
        # Define consistent field order for CSV output
        csv_fieldnames = [
            'version', 'timestamp', 'test_name', 'total_operations', 'duration_seconds',
            'operations_per_second', 'avg_operation_time_ms', 'min_operation_time_ms',
            'max_operation_time_ms', 'p95_operation_time_ms', 'memory_usage_mb',
            'successful_operations', 'failed_operations', 'collision_rate',
            'final_load_factor', 'items_stored', 'avg_10_random_reads_ms',
            'avg_10_random_writes_ms', 'total_read_batches', 'total_write_batches',
            'num_users', 'operations_per_user', 'read_write_ratio', 'update_frequency',
            'array_size'
        ]
        
        with open(filename, 'a', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=csv_fieldnames)
            
            # Write header if file doesn't exist
            if not file_exists:
                writer.writeheader()
            
            # Convert result to dict and ensure all fields exist with default values
            result_dict = asdict(result)
            
            # Add missing fields with default values for backward compatibility
            for field in csv_fieldnames:
                if field not in result_dict:
                    if field in ['avg_10_random_reads_ms', 'avg_10_random_writes_ms']:
                        result_dict[field] = 0.0
                    elif field in ['total_read_batches', 'total_write_batches']:
                        result_dict[field] = 0
                    else:
                        result_dict[field] = None
            
            # Write only the fields we want in the specified order
            ordered_result = {field: result_dict[field] for field in csv_fieldnames}
            writer.writerow(ordered_result)
        
        print(f"Results saved to {filename}")
    
    def save_results_to_json(self, result: BenchmarkResult, filename: str = "benchmark_results.json") -> None:
        """Save benchmark results to JSON file (append to list)."""
        results = []
        
        # Load existing results if file exists
        if os.path.exists(filename):
            try:
                with open(filename, 'r') as jsonfile:
                    results = json.load(jsonfile)
            except (json.JSONDecodeError, FileNotFoundError):
                results = []
        
        # Add new result
        results.append(asdict(result))
        
        # Save back to file
        with open(filename, 'w') as jsonfile:
            json.dump(results, jsonfile, indent=2)
        
        print(f"Results saved to {filename}")
    
    def run_benchmark(self, config: BenchmarkConfig, test_name: str = "baseline") -> BenchmarkResult:
        """Run a complete benchmark with the given configuration."""
        # Setup logger for this run
        self.logger = self.setup_logger(test_name)
        
        self.logger.info(f"Starting benchmark: {test_name}")
        self.logger.info(f"HashMap Implementation Version: {__version__}")
        self.logger.info(f"Configuration: {config.num_users} users, {config.operations_per_user} ops/user")
        self.logger.info(f"Read/Write ratio: {config.read_write_ratio:.1%} reads, {1-config.read_write_ratio:.1%} writes")
        self.logger.info(f"Update frequency: {config.update_frequency:.1%}")
        self.logger.info(f"Key size avg: {config.key_size_avg}, Value size avg: {config.value_size_avg}")
        
        print(f"Starting benchmark: {config.num_users} users, {config.operations_per_user} ops/user")
        print(f"Read/Write ratio: {config.read_write_ratio:.1%} reads")
        
        # Reset state
        RedisStore.arrayList = [None] * RedisStore.array_size
        RedisStore.array_filled = 0
        RedisStore.load_factor = 0
        self.operation_times = []
        self.successful_ops = 0
        self.failed_ops = 0
        self.keys_used = set()
        
        # Reset batch tracking
        self.read_batch_times = []
        self.write_batch_times = []
        self.current_read_batch = []
        self.current_write_batch = []
        
        self.logger.info(f"Initial HashMap state - Array size: {RedisStore.array_size}")
        
        start_time = time.perf_counter()
        initial_memory = self.get_memory_usage()
        self.logger.info(f"Initial memory usage: {initial_memory:.2f}MB")
        
        # Simulate users
        for user_id in range(config.num_users):
            if user_id % 100 == 0:
                progress_msg = f"Simulating user {user_id}/{config.num_users}..."
                print(progress_msg)
                self.logger.info(progress_msg)
                
                # Log intermediate stats every 100 users
                if user_id > 0:
                    self.logger.info(f"Intermediate stats - Load factor: {RedisStore.load_factor:.3f}, "
                                   f"Items stored: {RedisStore.array_filled}, "
                                   f"Successful ops: {self.successful_ops}, "
                                   f"Failed ops: {self.failed_ops}")
            
            self.simulate_user_operations(config)
        
        end_time = time.perf_counter()
        final_memory = self.get_memory_usage()
        
        self.logger.info(f"Final memory usage: {final_memory:.2f}MB")
        
        # Calculate results
        duration = end_time - start_time
        total_ops = self.successful_ops + self.failed_ops
        
        # Calculate batch metrics
        avg_10_random_reads_ms = statistics.mean(self.read_batch_times) if self.read_batch_times else 0
        avg_10_random_writes_ms = statistics.mean(self.write_batch_times) if self.write_batch_times else 0
        
        # Log final results
        self.logger.info(f"Benchmark completed in {duration:.2f}s")
        self.logger.info(f"Total operations: {total_ops:,}")
        self.logger.info(f"Operations per second: {total_ops/duration:.0f}")
        self.logger.info(f"Success rate: {self.successful_ops/total_ops:.1%}")
        self.logger.info(f"Final load factor: {RedisStore.load_factor:.3f}")
        self.logger.info(f"Memory usage: {final_memory - initial_memory:.2f}MB")
        self.logger.info(f"Read batches completed: {len(self.read_batch_times)}")
        self.logger.info(f"Write batches completed: {len(self.write_batch_times)}")
        self.logger.info(f"Average time per 10 random reads: {avg_10_random_reads_ms:.3f}ms")
        self.logger.info(f"Average time per 10 random writes: {avg_10_random_writes_ms:.3f}ms")
        
        return BenchmarkResult(
            version=__version__,
            timestamp=datetime.now().isoformat(),
            test_name=test_name,
            total_operations=total_ops,
            duration_seconds=duration,
            operations_per_second=total_ops / duration if duration > 0 else 0,
            avg_operation_time_ms=statistics.mean(self.operation_times) if self.operation_times else 0,
            min_operation_time_ms=min(self.operation_times) if self.operation_times else 0,
            max_operation_time_ms=max(self.operation_times) if self.operation_times else 0,
            p95_operation_time_ms=statistics.quantiles(self.operation_times, n=20)[18] if len(self.operation_times) > 20 else 0,
            memory_usage_mb=final_memory - initial_memory,
            successful_operations=self.successful_ops,
            failed_operations=self.failed_ops,
            collision_rate=self.calculate_collision_rate(),
            final_load_factor=RedisStore.load_factor,
            items_stored=RedisStore.array_filled,
            # New batch metrics
            avg_10_random_reads_ms=avg_10_random_reads_ms,
            avg_10_random_writes_ms=avg_10_random_writes_ms,
            total_read_batches=len(self.read_batch_times),
            total_write_batches=len(self.write_batch_times),
            # Config parameters for tracking
            num_users=config.num_users,
            operations_per_user=config.operations_per_user,
            read_write_ratio=config.read_write_ratio,
            update_frequency=config.update_frequency,
            array_size=RedisStore.array_size
        )
    
    def print_results(self, result: BenchmarkResult, config: BenchmarkConfig) -> None:
        """Print benchmark results in a readable format."""
        print("\n" + "="*60)
        print("BENCHMARK RESULTS")
        print("="*60)
        print(f"Configuration:")
        print(f"  Users: {config.num_users}")
        print(f"  Operations per user: {config.operations_per_user}")
        print(f"  Read/Write ratio: {config.read_write_ratio:.1%}/{1-config.read_write_ratio:.1%}")
        print(f"  Update frequency: {config.update_frequency:.1%}")
        print()
        print(f"Performance Metrics:")
        print(f"  Total operations: {result.total_operations:,}")
        print(f"  Duration: {result.duration_seconds:.2f}s")
        print(f"  Operations/second: {result.operations_per_second:,.0f}")
        print(f"  Average operation time: {result.avg_operation_time_ms:.3f}ms")
        print(f"  Min operation time: {result.min_operation_time_ms:.3f}ms")
        print(f"  Max operation time: {result.max_operation_time_ms:.3f}ms")
        print(f"  95th percentile: {result.p95_operation_time_ms:.3f}ms")
        print()
        print(f"Batch Performance Metrics:")
        print(f"  Average time per 10 random reads: {result.avg_10_random_reads_ms:.3f}ms")
        print(f"  Average time per 10 random writes: {result.avg_10_random_writes_ms:.3f}ms")
        print(f"  Total read batches completed: {result.total_read_batches}")
        print(f"  Total write batches completed: {result.total_write_batches}")
        print()
        print(f"System Metrics:")
        print(f"  Memory usage: {result.memory_usage_mb:.2f}MB")
        print(f"  Successful operations: {result.successful_operations:,}")
        print(f"  Failed operations: {result.failed_operations:,}")
        print(f"  Success rate: {result.successful_operations/result.total_operations:.1%}")
        print()
        print(f"HashMap Metrics:")
        print(f"  Final load factor: {result.final_load_factor:.3f}")
        print(f"  Collision rate: {result.collision_rate:.3f}")
        print(f"  Items stored: {result.items_stored}")
        print(f"  Array size: {result.array_size}")
        print(f"  Storage efficiency: {result.items_stored/result.array_size:.3f}")


def run_baseline_tests():
    """Run a series of baseline tests with different configurations."""
    benchmark = RedisStoreBenchmark()
    
    # Test scenarios
    scenarios = [
        ("light_load", BenchmarkConfig(
            num_users=100,
            operations_per_user=50,
            read_write_ratio=0.8,
            update_frequency=0.1
        )),
        ("medium_load", BenchmarkConfig(
            num_users=500,
            operations_per_user=100,
            read_write_ratio=0.7,
            update_frequency=0.2
        )),
        ("heavy_load", BenchmarkConfig(
            num_users=1000,
            operations_per_user=200,
            read_write_ratio=0.6,
            update_frequency=0.3
        )),
    ]
    
    for i, (test_name, config) in enumerate(scenarios, 1):
        print(f"\n{'='*60}")
        print(f"SCENARIO {i}: {test_name} - {config.num_users} users, {config.operations_per_user} ops/user")
        print(f"{'='*60}")
        
        result = benchmark.run_benchmark(config, test_name)
        benchmark.print_results(result, config)
        
        # Save results
        benchmark.save_results_to_csv(result)
        benchmark.save_results_to_json(result)
        
        # Log completion
        if benchmark.logger:
            benchmark.logger.info(f"Scenario {i} ({test_name}) completed successfully")
            benchmark.logger.info("Results saved to CSV and JSON files")
            benchmark.logger.info("=" * 60)
    
    print(f"\n{'='*60}")
    print("All baseline tests completed!")
    print("Results saved to benchmark_results.csv and benchmark_results.json")
    print(f"{'='*60}")


if __name__ == "__main__":
    run_baseline_tests()