
#!/bin/bash

set -e

echo "=================================="
echo " AWS Infrastructure Cleanup"
echo "=================================="

# Move to Terraform directory
cd "$(dirname "$0")/terraform"

# Verify Terraform state exists
if [ ! -f "terraform.tfstate" ]; then
    echo "No local Terraform state file found."
    exit 1
fi

echo ""
echo "Resources managed by Terraform:"
terraform state list

echo ""
read -r -p "Are you sure you want to destroy ALL Terraform-managed resources? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo "Cleanup cancelled."
    exit 0
fi

echo ""
echo "Starting Terraform destroy..."

terraform destroy -auto-approve

echo ""
echo "=================================="
echo " Cleanup completed successfully"
echo "=================================="
