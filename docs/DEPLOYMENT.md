# AI for Science Platform - Deployment Guide

This guide provides comprehensive instructions for deploying the AI for Science Platform to production.

## Prerequisites

### Required Tools
- [Azure CLI](https://docs.microsoft.com/en-us/cli/azure/install-azure-cli) (v2.40+)
- [Docker](https://docs.docker.com/get-docker/) (v20.10+)
- [Node.js](https://nodejs.org/) (v18+)
- [Python](https://www.python.org/) (v3.10+)
- [Git](https://git-scm.com/)

### Required Accounts
- Azure subscription with appropriate permissions
- GitHub account with repository access
- Clerk account for authentication
- Stripe account for payments
- OpenAI, Anthropic, and Cohere API accounts

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/your-org/ai-science-platform.git
cd ai-science-platform
```

### 2. Deploy Infrastructure
```bash
cd infrastructure
./deploy.sh
```

### 3. Configure Environment Variables
```bash
# Backend
cp backend/env.example backend/.env
# Edit backend/.env with your values

# Frontend
cp frontend/env.example frontend/.env.local
# Edit frontend/.env.local with your values
```

### 4. Deploy Applications
```bash
# Deploy backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Deploy frontend (in another terminal)
cd frontend
npm install
npm run build
npm start
```

## Detailed Deployment

### Infrastructure Deployment

The infrastructure is deployed using Azure Bicep templates and includes:

- **App Service Plan**: PremiumV3 with 2 instances
- **App Services**: Separate for backend and frontend
- **Azure SQL Database**: Standard S2 tier
- **Redis Cache**: Standard C1 tier
- **Key Vault**: For secrets management
- **Application Gateway**: With WAF protection
- **Application Insights**: For monitoring
- **Log Analytics**: For centralized logging

#### Deploy Infrastructure
```bash
# Login to Azure
az login

# Set variables
export RESOURCE_GROUP_NAME="rg-ai-science-platform"
export LOCATION="East US"
export ENVIRONMENT="prod"
export APP_NAME="ai-science-platform"
export DOMAIN_NAME="your-domain.com"
export ADMIN_EMAIL="admin@your-domain.com"

# Deploy
cd infrastructure
./deploy.sh
```

### Backend Deployment

#### 1. Database Setup
```bash
# Install database dependencies
pip install pyodbc

# Run migrations
cd backend
alembic upgrade head
```

#### 2. Environment Configuration
Create `backend/.env` with:
```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=your-secret-key
DATABASE_URL=mssql+pyodbc://...
REDIS_URL=redis://...
# ... other variables
```

#### 3. Deploy to Azure
```bash
# Using Azure CLI
az webapp deployment source config-zip \
  --resource-group rg-ai-science-platform \
  --name ai-science-platform-prod-backend \
  --src backend.zip
```

### Frontend Deployment

#### 1. Build Application
```bash
cd frontend
npm install
npm run build
```

#### 2. Environment Configuration
Create `frontend/.env.local` with:
```env
NEXT_PUBLIC_API_URL=https://your-backend.azurewebsites.net
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_...
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_...
```

#### 3. Deploy to Azure
```bash
# Using Azure CLI
az webapp deployment source config-zip \
  --resource-group rg-ai-science-platform \
  --name ai-science-platform-prod-frontend \
  --src frontend.zip
```

## CI/CD Pipeline

### GitHub Actions Setup

1. **Repository Secrets**: Add the following secrets to your GitHub repository:
   - `AZURE_WEBAPP_PUBLISH_PROFILE_BACKEND`
   - `AZURE_WEBAPP_PUBLISH_PROFILE_FRONTEND`
   - `API_URL`
   - `CLERK_PUBLISHABLE_KEY`
   - `STRIPE_PUBLISHABLE_KEY`
   - `SLACK_WEBHOOK` (optional)

2. **Workflow Triggers**:
   - Push to `main` branch: Full deployment
   - Push to `develop` branch: Staging deployment
   - Pull requests: Testing only

### Pipeline Stages

1. **Testing**: Unit tests, integration tests, security scans
2. **Build**: Compile and package applications
3. **Deploy**: Deploy to Azure App Service
4. **Load Testing**: Automated performance testing
5. **Monitoring**: Health checks and performance monitoring

## Monitoring and Alerting

### Application Insights
- **Performance Monitoring**: Track response times and throughput
- **Error Tracking**: Automatic error detection and reporting
- **Custom Metrics**: Business-specific metrics
- **Live Metrics**: Real-time application monitoring

### Log Analytics
- **Centralized Logging**: All application logs in one place
- **Query Capabilities**: KQL queries for log analysis
- **Alert Rules**: Automated alerting based on log patterns

### Alerts Configuration
- **CPU Usage**: Alert when > 80%
- **Memory Usage**: Alert when > 85%
- **Error Rate**: Alert when > 1%
- **Response Time**: Alert when P95 > 2s

## Security Configuration

### Network Security
- **Application Gateway**: WAF protection with OWASP rules
- **HTTPS Only**: All traffic encrypted
- **Private Endpoints**: Database and Redis access restricted

### Application Security
- **Authentication**: Clerk integration with JWT tokens
- **Authorization**: Role-based access control
- **Rate Limiting**: Redis-based rate limiting
- **Input Validation**: Comprehensive input sanitization

### Secrets Management
- **Azure Key Vault**: All secrets stored securely
- **Managed Identities**: No hardcoded credentials
- **Rotation**: Automatic secret rotation

## Performance Optimization

### Database Optimization
- **Connection Pooling**: Optimized connection management
- **Query Optimization**: Indexed queries and efficient queries
- **Read Replicas**: For read-heavy workloads

### Caching Strategy
- **Redis Caching**: Session and data caching
- **CDN**: Static asset delivery
- **Application Caching**: In-memory caching

### Load Balancing
- **Application Gateway**: Layer 7 load balancing
- **Auto-scaling**: Automatic scaling based on demand
- **Health Probes**: Continuous health monitoring

## Load Testing

### Test Scenarios
1. **Normal Load**: 50 users, typical usage patterns
2. **High Load**: 100 users, stress testing
3. **Document Upload**: File processing under load
4. **Subscription Flow**: Payment processing testing

### Running Load Tests
```bash
cd load-testing
./run_tests.sh
```

### Performance Targets
- **Response Time (P95)**: < 2 seconds
- **Response Time (P99)**: < 5 seconds
- **Error Rate**: < 1%
- **Throughput**: > 100 requests/second

## Troubleshooting

### Common Issues

#### 1. Database Connection Issues
```bash
# Check database connectivity
az sql db show --resource-group rg-ai-science-platform --server ai-science-platform-prod-sql --name ai-science-platform-prod-db

# Test connection
az webapp ssh --resource-group rg-ai-science-platform --name ai-science-platform-prod-backend
```

#### 2. Redis Connection Issues
```bash
# Check Redis status
az redis show --resource-group rg-ai-science-platform --name ai-science-platform-prod-redis
```

#### 3. Application Errors
```bash
# View application logs
az webapp log tail --resource-group rg-ai-science-platform --name ai-science-platform-prod-backend
```

### Health Checks
- **Backend**: `https://your-backend.azurewebsites.net/health`
- **Frontend**: `https://your-frontend.azurewebsites.net`
- **Metrics**: `https://your-backend.azurewebsites.net/metrics`

## Scaling

### Horizontal Scaling
```bash
# Scale App Service Plan
az appservice plan update \
  --resource-group rg-ai-science-platform \
  --name ai-science-platform-prod-plan \
  --number-of-workers 4
```

### Vertical Scaling
```bash
# Upgrade to higher tier
az appservice plan update \
  --resource-group rg-ai-science-platform \
  --name ai-science-platform-prod-plan \
  --sku P2v3
```

## Backup and Recovery

### Database Backups
- **Automatic Backups**: 7-day retention
- **Point-in-time Recovery**: Available
- **Geo-redundant Storage**: Enabled

### Application Backups
- **Configuration Backup**: Stored in Key Vault
- **Code Backup**: Git repository
- **Deployment Artifacts**: Stored in Azure Storage

## Maintenance

### Regular Tasks
1. **Security Updates**: Monthly security patches
2. **Dependency Updates**: Quarterly dependency updates
3. **Performance Reviews**: Monthly performance analysis
4. **Backup Verification**: Weekly backup tests

### Monitoring Tasks
1. **Alert Review**: Daily alert review
2. **Log Analysis**: Weekly log analysis
3. **Performance Metrics**: Daily performance monitoring
4. **Capacity Planning**: Monthly capacity review

## Support

### Documentation
- [API Documentation](https://your-backend.azurewebsites.net/docs)
- [User Guide](docs/USER_GUIDE.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)

### Contact
- **Technical Support**: support@your-domain.com
- **Emergency**: emergency@your-domain.com
- **Documentation**: docs@your-domain.com
