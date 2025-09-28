"""
Load testing configuration for AI for Science Platform.
Comprehensive load testing scenarios for production readiness.
"""

import json
import random
import time
from locust import HttpUser, task, between, events
from locust.exception import StopUser

# Test data
SAMPLE_DOCUMENTS = [
    "This is a research paper about artificial intelligence and machine learning applications in scientific research.",
    "The study examines the impact of climate change on biodiversity in tropical rainforests over the past decade.",
    "Our analysis shows significant improvements in patient outcomes when using the new treatment protocol.",
    "The economic implications of renewable energy adoption are becoming increasingly important for policy makers.",
    "This document outlines the methodology for conducting large-scale surveys in educational settings."
]

ANALYSIS_TYPES = [
    "summarization",
    "question_answering", 
    "translation",
    "sentiment_analysis",
    "keyword_extraction",
    "classification"
]

LLM_PROVIDERS = ["openai", "anthropic", "cohere"]


class WebsiteUser(HttpUser):
    """Base user class for load testing."""
    
    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks
    
    def on_start(self):
        """Called when a user starts."""
        self.login()
    
    def login(self):
        """Authenticate user."""
        # In a real test, you would use actual authentication
        # For now, we'll simulate with a mock token
        self.client.headers.update({
            "Authorization": "Bearer mock_token_12345",
            "Content-Type": "application/json"
        })
    
    @task(3)
    def health_check(self):
        """Test health endpoint."""
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")
    
    @task(2)
    def get_user_profile(self):
        """Test user profile endpoint."""
        with self.client.get("/api/v1/auth/me", catch_response=True) as response:
            if response.status_code in [200, 401]:  # 401 is expected for mock auth
                response.success()
            else:
                response.failure(f"User profile failed: {response.status_code}")
    
    @task(5)
    def create_analysis(self):
        """Test analysis creation."""
        document = random.choice(SAMPLE_DOCUMENTS)
        analysis_type = random.choice(ANALYSIS_TYPES)
        provider = random.choice(LLM_PROVIDERS)
        
        payload = {
            "title": f"Test Analysis - {analysis_type}",
            "description": f"Load test analysis for {analysis_type}",
            "analysis_type": analysis_type,
            "input_text": document,
            "llm_provider": provider,
            "llm_model": "gpt-3.5-turbo" if provider == "openai" else "claude-3-sonnet",
            "input_parameters": {
                "max_tokens": 500,
                "temperature": 0.7
            }
        }
        
        with self.client.post("/api/v1/analyses/", json=payload, catch_response=True) as response:
            if response.status_code in [200, 201, 401]:  # 401 is expected for mock auth
                response.success()
            else:
                response.failure(f"Analysis creation failed: {response.status_code}")
    
    @task(2)
    def list_analyses(self):
        """Test analysis listing."""
        with self.client.get("/api/v1/analyses/", catch_response=True) as response:
            if response.status_code in [200, 401]:  # 401 is expected for mock auth
                response.success()
            else:
                response.failure(f"Analysis listing failed: {response.status_code}")
    
    @task(1)
    def get_metrics(self):
        """Test metrics endpoint."""
        with self.client.get("/metrics", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Metrics failed: {response.status_code}")


class HighLoadUser(WebsiteUser):
    """User class for high load testing."""
    
    wait_time = between(0.5, 1.5)  # Faster requests
    
    @task(10)
    def rapid_analysis_creation(self):
        """Rapid analysis creation for stress testing."""
        document = random.choice(SAMPLE_DOCUMENTS)
        analysis_type = random.choice(ANALYSIS_TYPES)
        
        payload = {
            "title": f"Rapid Test - {analysis_type}",
            "analysis_type": analysis_type,
            "input_text": document[:100],  # Shorter text for faster processing
            "llm_provider": "openai",
            "llm_model": "gpt-3.5-turbo"
        }
        
        with self.client.post("/api/v1/analyses/", json=payload, catch_response=True) as response:
            if response.status_code in [200, 201, 401, 429]:  # 429 for rate limiting
                response.success()
            else:
                response.failure(f"Rapid analysis failed: {response.status_code}")


class DocumentUploadUser(WebsiteUser):
    """User class for document upload testing."""
    
    @task(3)
    def upload_document(self):
        """Test document upload."""
        # Simulate file upload
        files = {
            "file": ("test_document.txt", random.choice(SAMPLE_DOCUMENTS), "text/plain")
        }
        
        data = {
            "title": f"Test Document {random.randint(1, 1000)}",
            "category": "research"
        }
        
        with self.client.post("/api/v1/documents/upload", files=files, data=data, catch_response=True) as response:
            if response.status_code in [200, 201, 401]:
                response.success()
            else:
                response.failure(f"Document upload failed: {response.status_code}")
    
    @task(2)
    def list_documents(self):
        """Test document listing."""
        with self.client.get("/api/v1/documents/", catch_response=True) as response:
            if response.status_code in [200, 401]:
                response.success()
            else:
                response.failure(f"Document listing failed: {response.status_code}")


class SubscriptionUser(WebsiteUser):
    """User class for subscription and payment testing."""
    
    @task(1)
    def get_subscription(self):
        """Test subscription retrieval."""
        with self.client.get("/api/v1/subscriptions/", catch_response=True) as response:
            if response.status_code in [200, 401]:
                response.success()
            else:
                response.failure(f"Subscription retrieval failed: {response.status_code}")
    
    @task(1)
    def create_payment_intent(self):
        """Test payment intent creation."""
        payload = {
            "plan_type": "professional",
            "amount": 2999,  # $29.99 in cents
            "currency": "usd"
        }
        
        with self.client.post("/api/v1/subscriptions/payment-intent", json=payload, catch_response=True) as response:
            if response.status_code in [200, 201, 401]:
                response.success()
            else:
                response.failure(f"Payment intent creation failed: {response.status_code}")


# Custom event handlers for monitoring
@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, context, **kwargs):
    """Log request details for analysis."""
    if exception:
        print(f"Request failed: {name} - {exception}")
    else:
        print(f"Request completed: {name} - {response_time}ms")


@events.user_error.add_listener
def on_user_error(user_instance, exception, tb, **kwargs):
    """Handle user errors."""
    print(f"User error: {exception}")


# Test scenarios
class Scenario1_NormalLoad(WebsiteUser):
    """Normal load scenario - typical user behavior."""
    weight = 70
    wait_time = between(2, 5)


class Scenario2_HighLoad(HighLoadUser):
    """High load scenario - stress testing."""
    weight = 20
    wait_time = between(0.5, 2)


class Scenario3_DocumentHeavy(DocumentUploadUser):
    """Document-heavy scenario - file upload testing."""
    weight = 5
    wait_time = between(3, 8)


class Scenario4_SubscriptionHeavy(SubscriptionUser):
    """Subscription-heavy scenario - payment testing."""
    weight = 5
    wait_time = between(5, 10)


# Performance thresholds
PERFORMANCE_THRESHOLDS = {
    "response_time_p95": 2000,  # 95% of requests under 2 seconds
    "response_time_p99": 5000,  # 99% of requests under 5 seconds
    "error_rate": 0.01,  # Less than 1% error rate
    "throughput": 100,  # At least 100 requests per second
}

# Load testing configuration
LOAD_TEST_CONFIG = {
    "users": {
        "normal": 50,
        "high": 20,
        "document": 10,
        "subscription": 5
    },
    "spawn_rate": 2,  # Users per second
    "run_time": "10m",  # Test duration
    "host": "http://localhost:8000"
}
