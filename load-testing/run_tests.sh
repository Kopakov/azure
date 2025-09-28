#!/bin/bash

# Load Testing Script for AI for Science Platform
# Comprehensive load testing with multiple scenarios

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
HOST=${HOST:-"http://localhost:8000"}
OUTPUT_DIR="results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Create results directory
mkdir -p $OUTPUT_DIR

echo -e "${BLUE}🚀 Starting Load Tests for AI for Science Platform${NC}"
echo -e "${BLUE}Host: $HOST${NC}"
echo -e "${BLUE}Timestamp: $TIMESTAMP${NC}"
echo ""

# Function to run a test scenario
run_test() {
    local scenario_name=$1
    local users=$2
    local spawn_rate=$3
    local run_time=$4
    local output_file="$OUTPUT_DIR/${scenario_name}_${TIMESTAMP}.html"
    
    echo -e "${YELLOW}📊 Running $scenario_name scenario...${NC}"
    echo -e "   Users: $users"
    echo -e "   Spawn Rate: $spawn_rate users/second"
    echo -e "   Duration: $run_time"
    echo -e "   Output: $output_file"
    
    locust \
        --host=$HOST \
        --users=$users \
        --spawn-rate=$spawn_rate \
        --run-time=$run_time \
        --html=$output_file \
        --headless \
        --only-summary \
        --csv="$OUTPUT_DIR/${scenario_name}_${TIMESTAMP}" \
        --locustfile=locustfile.py
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ $scenario_name completed successfully${NC}"
    else
        echo -e "${RED}❌ $scenario_name failed${NC}"
    fi
    echo ""
}

# Function to check if server is running
check_server() {
    echo -e "${YELLOW}🔍 Checking if server is running...${NC}"
    
    if curl -s -f "$HOST/health" > /dev/null; then
        echo -e "${GREEN}✅ Server is running and healthy${NC}"
    else
        echo -e "${RED}❌ Server is not responding at $HOST${NC}"
        echo -e "${YELLOW}Please start the server before running load tests${NC}"
        exit 1
    fi
    echo ""
}

# Function to generate summary report
generate_summary() {
    local summary_file="$OUTPUT_DIR/summary_${TIMESTAMP}.md"
    
    echo -e "${YELLOW}📝 Generating summary report...${NC}"
    
    cat > $summary_file << EOF
# Load Testing Summary - $TIMESTAMP

## Test Configuration
- **Host**: $HOST
- **Timestamp**: $TIMESTAMP
- **Test Duration**: Various scenarios

## Test Scenarios

### 1. Normal Load Test
- **Users**: 50
- **Spawn Rate**: 2 users/second
- **Duration**: 5 minutes
- **Purpose**: Typical user behavior simulation

### 2. High Load Test
- **Users**: 100
- **Spawn Rate**: 5 users/second
- **Duration**: 10 minutes
- **Purpose**: Stress testing and peak load simulation

### 3. Document Upload Test
- **Users**: 20
- **Spawn Rate**: 1 user/second
- **Duration**: 5 minutes
- **Purpose**: File upload and processing testing

### 4. Subscription Test
- **Users**: 10
- **Spawn Rate**: 1 user/second
- **Duration**: 3 minutes
- **Purpose**: Payment and subscription flow testing

## Performance Thresholds
- **Response Time (95th percentile)**: < 2000ms
- **Response Time (99th percentile)**: < 5000ms
- **Error Rate**: < 1%
- **Throughput**: > 100 requests/second

## Results
Check individual HTML reports for detailed results:
- \`normal_load_${TIMESTAMP}.html\`
- \`high_load_${TIMESTAMP}.html\`
- \`document_upload_${TIMESTAMP}.html\`
- \`subscription_${TIMESTAMP}.html\`

## CSV Data
Raw data available in CSV format for further analysis:
- \`normal_load_${TIMESTAMP}_requests.csv\`
- \`high_load_${TIMESTAMP}_requests.csv\`
- \`document_upload_${TIMESTAMP}_requests.csv\`
- \`subscription_${TIMESTAMP}_requests.csv\`
EOF

    echo -e "${GREEN}✅ Summary report generated: $summary_file${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}🔧 Setting up load testing environment...${NC}"
    
    # Check if locust is installed
    if ! command -v locust &> /dev/null; then
        echo -e "${RED}❌ Locust is not installed${NC}"
        echo -e "${YELLOW}Install with: pip install locust${NC}"
        exit 1
    fi
    
    # Check server
    check_server
    
    echo -e "${BLUE}🎯 Starting load test scenarios...${NC}"
    echo ""
    
    # Scenario 1: Normal Load
    run_test "normal_load" 50 2 "5m"
    
    # Wait between tests
    echo -e "${YELLOW}⏳ Waiting 30 seconds before next test...${NC}"
    sleep 30
    
    # Scenario 2: High Load
    run_test "high_load" 100 5 "10m"
    
    # Wait between tests
    echo -e "${YELLOW}⏳ Waiting 30 seconds before next test...${NC}"
    sleep 30
    
    # Scenario 3: Document Upload
    run_test "document_upload" 20 1 "5m"
    
    # Wait between tests
    echo -e "${YELLOW}⏳ Waiting 30 seconds before next test...${NC}"
    sleep 30
    
    # Scenario 4: Subscription
    run_test "subscription" 10 1 "3m"
    
    # Generate summary
    generate_summary
    
    echo -e "${GREEN}🎉 All load tests completed!${NC}"
    echo -e "${BLUE}📊 Results available in: $OUTPUT_DIR/${NC}"
    echo ""
    echo -e "${YELLOW}📋 Quick Summary:${NC}"
    echo -e "   - HTML Reports: $OUTPUT_DIR/*_${TIMESTAMP}.html"
    echo -e "   - CSV Data: $OUTPUT_DIR/*_${TIMESTAMP}_*.csv"
    echo -e "   - Summary: $OUTPUT_DIR/summary_${TIMESTAMP}.md"
}

# Run main function
main "$@"
