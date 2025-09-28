# Load Testing Guide - AI for Science Platform

This guide provides comprehensive instructions for load testing the AI for Science Platform to ensure production readiness.

## Overview

The load testing suite is designed to validate the platform's performance under various load conditions, ensuring it can handle production traffic while maintaining acceptable response times and error rates.

## Test Scenarios

### 1. Normal Load Test
- **Users**: 50 concurrent users
- **Duration**: 5 minutes
- **Pattern**: Typical user behavior simulation
- **Purpose**: Validate normal operation under expected load

### 2. High Load Test
- **Users**: 100 concurrent users
- **Duration**: 10 minutes
- **Pattern**: Stress testing with rapid requests
- **Purpose**: Identify breaking points and performance bottlenecks

### 3. Document Upload Test
- **Users**: 20 concurrent users
- **Duration**: 5 minutes
- **Pattern**: File upload and processing
- **Purpose**: Test document processing under load

### 4. Subscription Test
- **Users**: 10 concurrent users
- **Duration**: 3 minutes
- **Pattern**: Payment and subscription flows
- **Purpose**: Validate payment processing reliability

## Performance Targets

| Metric | Target | Critical |
|--------|--------|----------|
| Response Time (P95) | < 2 seconds | < 5 seconds |
| Response Time (P99) | < 5 seconds | < 10 seconds |
| Error Rate | < 1% | < 5% |
| Throughput | > 100 req/s | > 50 req/s |
| CPU Usage | < 80% | < 95% |
| Memory Usage | < 85% | < 95% |

## Prerequisites

### Required Tools
- [Locust](https://locust.io/) (v2.17+)
- [Python](https://www.python.org/) (v3.10+)
- [curl](https://curl.se/) for health checks

### Installation
```bash
# Install Locust
pip install locust

# Install additional dependencies
pip install requests prometheus-client
```

## Running Load Tests

### Quick Start
```bash
# Navigate to load testing directory
cd load-testing

# Make script executable
chmod +x run_tests.sh

# Run all test scenarios
./run_tests.sh
```

### Individual Test Scenarios
```bash
# Normal load test only
locust --host=http://localhost:8000 --users=50 --spawn-rate=2 --run-time=5m --headless

# High load test only
locust --host=http://localhost:8000 --users=100 --spawn-rate=5 --run-time=10m --headless

# Document upload test only
locust --host=http://localhost:8000 --users=20 --spawn-rate=1 --run-time=5m --headless --locustfile=locustfile.py

# Subscription test only
locust --host=http://localhost:8000 --users=10 --spawn-rate=1 --run-time=3m --headless --locustfile=locustfile.py
```

### Custom Configuration
```bash
# Custom parameters
locust \
  --host=https://your-api.com \
  --users=200 \
  --spawn-rate=10 \
  --run-time=15m \
  --headless \
  --html=results/custom_test.html \
  --csv=results/custom_test
```

## Test Data

### Sample Documents
The test suite includes various sample documents for testing:
- Research papers (AI/ML topics)
- Scientific studies (climate change, biodiversity)
- Medical research (patient outcomes)
- Economic analysis (renewable energy)
- Educational surveys (methodology)

### Analysis Types
- Summarization
- Question Answering
- Translation
- Sentiment Analysis
- Keyword Extraction
- Classification

### LLM Providers
- OpenAI (GPT-3.5-turbo, GPT-4)
- Anthropic (Claude-3-sonnet)
- Cohere (Command models)

## Monitoring During Tests

### Real-time Monitoring
```bash
# Monitor application logs
az webapp log tail --resource-group rg-ai-science-platform --name ai-science-platform-prod-backend

# Monitor metrics
curl https://your-api.com/metrics

# Monitor health
curl https://your-api.com/health
```

### Azure Monitoring
- **Application Insights**: Real-time performance metrics
- **Log Analytics**: Centralized logging and analysis
- **Azure Monitor**: Infrastructure monitoring
- **Alerts**: Automated alerting on thresholds

## Test Results Analysis

### HTML Reports
After each test, HTML reports are generated with:
- Response time distribution
- Request rate over time
- Error rate analysis
- User behavior patterns

### CSV Data
Raw data is exported in CSV format for detailed analysis:
- `*_requests.csv`: Individual request details
- `*_stats.csv`: Aggregate statistics
- `*_failures.csv`: Failed request details

### Key Metrics to Analyze

#### Response Times
- **Average**: Overall system performance
- **P95**: 95% of requests under this time
- **P99**: 99% of requests under this time
- **Max**: Worst-case performance

#### Throughput
- **Requests per second**: System capacity
- **Peak throughput**: Maximum sustained load
- **Throughput stability**: Consistency over time

#### Error Analysis
- **Error rate**: Percentage of failed requests
- **Error types**: Categorization of failures
- **Error patterns**: Timing and frequency

## Performance Optimization

### Database Optimization
```sql
-- Add indexes for frequently queried columns
CREATE INDEX idx_user_id ON analyses(user_id);
CREATE INDEX idx_status ON analyses(status);
CREATE INDEX idx_created_at ON analyses(created_at);

-- Optimize queries
EXPLAIN ANALYZE SELECT * FROM analyses WHERE user_id = ? AND status = ?;
```

### Caching Strategy
```python
# Redis caching for frequently accessed data
@cache_result(expire=300, key_prefix="user")
async def get_user_profile(user_id: str):
    # Implementation
    pass

# Application-level caching
from functools import lru_cache

@lru_cache(maxsize=128)
def get_analysis_config(analysis_type: str):
    # Implementation
    pass
```

### Connection Pooling
```python
# Database connection pooling
DATABASE_POOL_SIZE = 20
DATABASE_MAX_OVERFLOW = 30
DATABASE_POOL_TIMEOUT = 30
DATABASE_POOL_RECYCLE = 3600

# Redis connection pooling
REDIS_POOL_SIZE = 10
```

## Troubleshooting

### Common Issues

#### 1. High Response Times
**Symptoms**: P95 > 2 seconds, P99 > 5 seconds
**Causes**:
- Database query performance
- External API latency
- Insufficient resources
- Inefficient algorithms

**Solutions**:
- Optimize database queries
- Implement caching
- Scale resources
- Profile and optimize code

#### 2. High Error Rates
**Symptoms**: Error rate > 1%
**Causes**:
- Resource exhaustion
- External service failures
- Configuration issues
- Code bugs

**Solutions**:
- Increase resource limits
- Implement retry logic
- Fix configuration
- Debug and fix code

#### 3. Memory Issues
**Symptoms**: High memory usage, out of memory errors
**Causes**:
- Memory leaks
- Large data processing
- Inefficient data structures
- Insufficient memory allocation

**Solutions**:
- Profile memory usage
- Optimize data processing
- Implement pagination
- Increase memory allocation

#### 4. Database Connection Issues
**Symptoms**: Connection timeouts, pool exhaustion
**Causes**:
- Insufficient connection pool size
- Long-running queries
- Database performance issues
- Network problems

**Solutions**:
- Increase pool size
- Optimize queries
- Monitor database performance
- Check network connectivity

### Debugging Commands
```bash
# Check application status
curl -f https://your-api.com/health

# Monitor database connections
az sql db show --resource-group rg-ai-science-platform --server ai-science-platform-prod-sql --name ai-science-platform-prod-db

# Check Redis status
az redis show --resource-group rg-ai-science-platform --name ai-science-platform-prod-redis

# View application logs
az webapp log tail --resource-group rg-ai-science-platform --name ai-science-platform-prod-backend
```

## Continuous Load Testing

### Automated Testing
The CI/CD pipeline includes automated load testing:
- Triggered on main branch deployments
- Runs after successful deployment
- Generates reports and alerts
- Stores results for trend analysis

### Scheduled Testing
```bash
# Daily load tests (cron job)
0 2 * * * /path/to/load-testing/run_tests.sh

# Weekly comprehensive tests
0 3 * * 0 /path/to/load-testing/run_comprehensive_tests.sh
```

### Performance Regression Detection
- Compare metrics across test runs
- Set up alerts for performance degradation
- Track performance trends over time
- Identify performance bottlenecks early

## Best Practices

### Test Design
1. **Realistic Scenarios**: Use real-world usage patterns
2. **Gradual Ramp-up**: Start with low load, increase gradually
3. **Sustained Load**: Test under sustained load conditions
4. **Peak Load**: Test peak load scenarios
5. **Recovery Testing**: Test system recovery after load

### Test Execution
1. **Baseline Testing**: Establish performance baselines
2. **Regular Testing**: Run tests regularly
3. **Documentation**: Document all test results
4. **Analysis**: Analyze results thoroughly
5. **Action**: Take action on performance issues

### Monitoring
1. **Real-time Monitoring**: Monitor during tests
2. **Alerting**: Set up appropriate alerts
3. **Logging**: Enable comprehensive logging
4. **Metrics**: Track key performance metrics
5. **Trends**: Monitor performance trends

## Tools and Resources

### Load Testing Tools
- **Locust**: Primary load testing tool
- **Apache Bench**: Simple HTTP load testing
- **JMeter**: GUI-based load testing
- **Artillery**: Node.js load testing

### Monitoring Tools
- **Application Insights**: Azure monitoring
- **Prometheus**: Metrics collection
- **Grafana**: Metrics visualization
- **ELK Stack**: Log analysis

### Performance Tools
- **Profiler**: Python profiling
- **Memory Profiler**: Memory usage analysis
- **Database Profiler**: Query performance analysis
- **Network Monitor**: Network performance analysis

## Conclusion

Load testing is essential for ensuring the AI for Science Platform can handle production traffic reliably. By following this guide and implementing the recommended practices, you can identify and resolve performance issues before they impact users.

For additional support or questions, please refer to the main documentation or contact the development team.
