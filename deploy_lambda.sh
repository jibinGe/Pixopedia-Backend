#!/bin/bash

# Configuration
export PROFILE=pixopedia
export REGION=ap-south-1
export BUCKET=my-pixopedia-deploy-bucket
export S3_KEY=deployments/pixopedia-fastapi.zip
export LAMBDA_NAME=pixopedia-fastapi

# Color codes for better visibility
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Parse command line arguments
FULL_REBUILD=false
if [ "$1" == "--full" ] || [ "$1" == "-f" ]; then
    FULL_REBUILD=true
fi

echo "========================================="
echo "Lambda Deployment Script"
echo "========================================="

if [ "$FULL_REBUILD" = true ]; then
    echo -e "${YELLOW}Mode: FULL REBUILD (dependencies + code)${NC}"
    echo ""
    
    # Step 1: Clean up old builds
    echo "Cleaning up old builds..."
    rm -rf package
    rm -f pixopedia-fastapi.zip
    
    # Step 2: Create package directory
    echo "Creating package directory..."
    mkdir -p package
    
    # Step 3: Install dependencies with platform-specific wheels
    echo "Installing dependencies for Linux platform..."
    echo "(This may take a few minutes...)"
    pip install -r requirements.txt \
      -t package/ \
      --platform manylinux2014_x86_64 \
      --only-binary=:all: \
      --implementation cp \
      --python-version 3.10 \
      --upgrade
    
    if [ $? -ne 0 ]; then
        echo -e "${RED}Error: Failed to install dependencies.${NC}"
        echo "This method requires pip >= 20.3"
        echo "Upgrade pip: pip install --upgrade pip"
        exit 1
    fi
    
    echo -e "${GREEN}Dependencies installed successfully!${NC}"
else
    echo -e "${GREEN}Mode: QUICK DEPLOY (code only)${NC}"
    echo ""
    
    # Check if package directory exists
    if [ ! -d "package" ]; then
        echo -e "${RED}Error: package/ directory not found!${NC}"
        echo "Run with --full flag to do a full rebuild first:"
        echo "  ./deploy_lambda.sh --full"
        exit 1
    fi
    
    echo "Using existing dependencies in package/ directory"
    echo "Removing old code files..."
    
    # Remove old code files from package (but keep dependencies)
    rm -rf package/app
    rm -f package/lambda_function.py
    
    # Clean up old zip
    rm -f pixopedia-fastapi.zip
fi

# Step 4: Copy application code to package
echo "Copying application code..."
cp -r app package/
cp lambda_function.py package/

echo -e "${GREEN}Code copied successfully!${NC}"

# Step 5: Create deployment ZIP
echo "Creating deployment package..."
cd package
zip -r ../pixopedia-fastapi.zip . -q
cd ..

# Check ZIP size
if [ -f pixopedia-fastapi.zip ]; then
    ZIP_SIZE=$(du -h pixopedia-fastapi.zip | cut -f1)
    echo "Deployment package size: $ZIP_SIZE"
    
    FILE_SIZE=$(stat -f%z pixopedia-fastapi.zip 2>/dev/null || stat -c%s pixopedia-fastapi.zip 2>/dev/null)
    if [ $FILE_SIZE -gt 52428800 ]; then
        echo -e "${YELLOW}Warning: Package size exceeds 50MB. Consider using Lambda Layers for dependencies.${NC}"
    fi
else
    echo -e "${RED}Error: Failed to create ZIP file${NC}"
    exit 1
fi

# Step 6: Upload to S3
echo "Uploading to S3..."
aws s3 cp pixopedia-fastapi.zip s3://${BUCKET}/${S3_KEY} \
  --profile ${PROFILE} \
  --region ${REGION}

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Failed to upload to S3${NC}"
    exit 1
fi

echo -e "${GREEN}Upload successful!${NC}"

# Step 7: Update Lambda function
echo "Updating Lambda function..."
aws lambda update-function-code \
  --function-name ${LAMBDA_NAME} \
  --s3-bucket ${BUCKET} \
  --s3-key ${S3_KEY} \
  --profile ${PROFILE} \
  --region ${REGION} \
  > /dev/null

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Failed to update Lambda function${NC}"
    exit 1
fi

echo -e "${GREEN}Lambda function updated successfully!${NC}"

# Step 8: Wait for update to complete
echo "Waiting for function update to complete..."
aws lambda wait function-updated \
  --function-name ${LAMBDA_NAME} \
  --profile ${PROFILE} \
  --region ${REGION}

echo ""
echo "========================================="
echo -e "${GREEN}Deployment complete!${NC}"
echo "========================================="

if [ "$FULL_REBUILD" = true ]; then
    echo -e "${YELLOW}Note: package/ directory has been created with all dependencies${NC}"
    echo "For future code-only changes, run without --full flag"
fi

# Optional: Clean up zip file only (keep package directory)
echo ""
read -p "Do you want to delete the ZIP file? (package/ will be kept) (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -f pixopedia-fastapi.zip
    echo "ZIP file deleted!"
fi

echo ""
echo "Usage:"
echo "  Quick deploy (code only):  ./deploy_lambda.sh"
echo "  Full rebuild:              ./deploy_lambda.sh --full"