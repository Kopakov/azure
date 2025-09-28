#!/bin/bash

# Azure Infrastructure Deployment Script
# Deploys production-ready infrastructure for AI for Science Platform

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
RESOURCE_GROUP_NAME=${RESOURCE_GROUP_NAME:-"rg-ai-science-platform"}
LOCATION=${LOCATION:-"East US"}
ENVIRONMENT=${ENVIRONMENT:-"prod"}
APP_NAME=${APP_NAME:-"ai-science-platform"}
DOMAIN_NAME=${DOMAIN_NAME:-"ai-science-platform.com"}
ADMIN_EMAIL=${ADMIN_EMAIL:-"admin@ai-science-platform.com"}

echo -e "${BLUE}🚀 Deploying AI for Science Platform Infrastructure${NC}"
echo -e "${BLUE}Resource Group: $RESOURCE_GROUP_NAME${NC}"
echo -e "${BLUE}Location: $LOCATION${NC}"
echo -e "${BLUE}Environment: $ENVIRONMENT${NC}"
echo ""

# Function to check if Azure CLI is installed and logged in
check_azure_cli() {
    echo -e "${YELLOW}🔍 Checking Azure CLI...${NC}"
    
    if ! command -v az &> /dev/null; then
        echo -e "${RED}❌ Azure CLI is not installed${NC}"
        echo -e "${YELLOW}Install with: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli${NC}"
        exit 1
    fi
    
    # Check if logged in
    if ! az account show &> /dev/null; then
        echo -e "${RED}❌ Not logged in to Azure CLI${NC}"
        echo -e "${YELLOW}Login with: az login${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✅ Azure CLI is ready${NC}"
}

# Function to create resource group
create_resource_group() {
    echo -e "${YELLOW}📦 Creating resource group...${NC}"
    
    if az group show --name $RESOURCE_GROUP_NAME &> /dev/null; then
        echo -e "${YELLOW}⚠️  Resource group already exists${NC}"
    else
        az group create \
            --name $RESOURCE_GROUP_NAME \
            --location "$LOCATION" \
            --tags Environment=$ENVIRONMENT Application=$APP_NAME ManagedBy=Bicep
        
        echo -e "${GREEN}✅ Resource group created${NC}"
    fi
}

# Function to deploy Bicep template
deploy_bicep() {
    echo -e "${YELLOW}🏗️  Deploying Bicep template...${NC}"
    
    # Generate random password for SQL admin
    SQL_ADMIN_PASSWORD=$(openssl rand -base64 32)
    
    az deployment group create \
        --resource-group $RESOURCE_GROUP_NAME \
        --template-file main.bicep \
        --parameters \
            environment=$ENVIRONMENT \
            appName=$APP_NAME \
            domainName=$DOMAIN_NAME \
            adminEmail=$ADMIN_EMAIL \
            sqlAdminPassword="$SQL_ADMIN_PASSWORD" \
        --verbose
    
    echo -e "${GREEN}✅ Bicep template deployed${NC}"
}

# Function to configure Key Vault secrets
configure_key_vault() {
    echo -e "${YELLOW}🔐 Configuring Key Vault secrets...${NC}"
    
    KEY_VAULT_NAME="${APP_NAME}-${ENVIRONMENT}-kv"
    
    # Get current user object ID
    USER_OBJECT_ID=$(az ad signed-in-user show --query id -o tsv)
    
    # Grant access to Key Vault
    az keyvault set-policy \
        --name $KEY_VAULT_NAME \
        --object-id $USER_OBJECT_ID \
        --secret-permissions get list set delete
    
    # Store secrets (you would replace these with actual values)
    az keyvault secret set \
        --vault-name $KEY_VAULT_NAME \
        --name "clerk-secret-key" \
        --value "your-clerk-secret-key"
    
    az keyvault secret set \
        --vault-name $KEY_VAULT_NAME \
        --name "stripe-secret-key" \
        --value "your-stripe-secret-key"
    
    az keyvault secret set \
        --vault-name $KEY_VAULT_NAME \
        --name "openai-api-key" \
        --value "your-openai-api-key"
    
    az keyvault secret set \
        --vault-name $KEY_VAULT_NAME \
        --name "anthropic-api-key" \
        --value "your-anthropic-api-key"
    
    az keyvault secret set \
        --vault-name $KEY_VAULT_NAME \
        --name "cohere-api-key" \
        --value "your-cohere-api-key"
    
    echo -e "${GREEN}✅ Key Vault configured${NC}"
}

# Function to configure App Service settings
configure_app_services() {
    echo -e "${YELLOW}⚙️  Configuring App Service settings...${NC}"
    
    BACKEND_APP_NAME="${APP_NAME}-${ENVIRONMENT}-backend"
    FRONTEND_APP_NAME="${APP_NAME}-${ENVIRONMENT}-frontend"
    KEY_VAULT_NAME="${APP_NAME}-${ENVIRONMENT}-kv"
    
    # Configure backend app settings
    az webapp config appsettings set \
        --resource-group $RESOURCE_GROUP_NAME \
        --name $BACKEND_APP_NAME \
        --settings \
            "AZURE_CLIENT_ID=$(az ad signed-in-user show --query appId -o tsv)" \
            "AZURE_TENANT_ID=$(az account show --query tenantId -o tsv)" \
            "KEY_VAULT_URL=https://${KEY_VAULT_NAME}.vault.azure.net/"
    
    # Configure frontend app settings
    az webapp config appsettings set \
        --resource-group $RESOURCE_GROUP_NAME \
        --name $FRONTEND_APP_NAME \
        --settings \
            "NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=your-clerk-publishable-key" \
            "NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=your-stripe-publishable-key"
    
    echo -e "${GREEN}✅ App Service settings configured${NC}"
}

# Function to enable monitoring
enable_monitoring() {
    echo -e "${YELLOW}📊 Enabling monitoring...${NC}"
    
    # Enable Application Insights
    BACKEND_APP_NAME="${APP_NAME}-${ENVIRONMENT}-backend"
    FRONTEND_APP_NAME="${APP_NAME}-${ENVIRONMENT}-frontend"
    
    # Link App Services to Application Insights
    az monitor app-insights component connect-webapp \
        --resource-group $RESOURCE_GROUP_NAME \
        --app $BACKEND_APP_NAME \
        --app-insights "${APP_NAME}-${ENVIRONMENT}-insights"
    
    az monitor app-insights component connect-webapp \
        --resource-group $RESOURCE_GROUP_NAME \
        --app $FRONTEND_APP_NAME \
        --app-insights "${APP_NAME}-${ENVIRONMENT}-insights"
    
    echo -e "${GREEN}✅ Monitoring enabled${NC}"
}

# Function to display deployment summary
display_summary() {
    echo -e "${BLUE}🎉 Deployment completed successfully!${NC}"
    echo ""
    echo -e "${YELLOW}📋 Deployment Summary:${NC}"
    echo -e "   Resource Group: $RESOURCE_GROUP_NAME"
    echo -e "   Location: $LOCATION"
    echo -e "   Environment: $ENVIRONMENT"
    echo ""
    echo -e "${YELLOW}🌐 Application URLs:${NC}"
    
    # Get application URLs
    BACKEND_URL=$(az webapp show --resource-group $RESOURCE_GROUP_NAME --name "${APP_NAME}-${ENVIRONMENT}-backend" --query defaultHostName -o tsv)
    FRONTEND_URL=$(az webapp show --resource-group $RESOURCE_GROUP_NAME --name "${APP_NAME}-${ENVIRONMENT}-frontend" --query defaultHostName -o tsv)
    
    echo -e "   Backend API: https://$BACKEND_URL"
    echo -e "   Frontend App: https://$FRONTEND_URL"
    echo ""
    echo -e "${YELLOW}🔧 Next Steps:${NC}"
    echo -e "   1. Update DNS records to point to the Application Gateway"
    echo -e "   2. Configure SSL certificates for your domain"
    echo -e "   3. Deploy your application code"
    echo -e "   4. Configure monitoring and alerting"
    echo -e "   5. Set up CI/CD pipeline"
    echo ""
    echo -e "${YELLOW}📚 Useful Commands:${NC}"
    echo -e "   View logs: az webapp log tail --resource-group $RESOURCE_GROUP_NAME --name $BACKEND_APP_NAME"
    echo -e "   Restart app: az webapp restart --resource-group $RESOURCE_GROUP_NAME --name $BACKEND_APP_NAME"
    echo -e "   Scale app: az webapp update --resource-group $RESOURCE_GROUP_NAME --name $BACKEND_APP_NAME --sku P2v3"
}

# Main execution
main() {
    check_azure_cli
    create_resource_group
    deploy_bicep
    configure_key_vault
    configure_app_services
    enable_monitoring
    display_summary
}

# Run main function
main "$@"
