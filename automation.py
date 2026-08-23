import os
import sys
import logging
import requests

# 1. Setup Logging for enterprise-grade tracking
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# 2. Securely load API Keys from Environment Variables (Never hardcode credentials!)
CRM_API_KEY = os.getenv("CRM_PROD_API_KEY")
INVOICE_API_KEY = os.getenv("INVOICE_PROD_API_KEY")

if not CRM_API_KEY or not INVOICE_API_KEY:
    logging.error("Missing API configuration tokens. Script terminating.")
    sys.exit(1)

# 3. Define API Endpoints and Headers
CRM_URL = "https://examplecrm.com"
INVOICE_URL = "https://exampleinvoice.com"

crm_headers = {
    "Authorization": f"Bearer {CRM_API_KEY}",
    "Content-Type": "application/json"
}

invoice_headers = {
    "Authorization": f"Bearer {INVOICE_API_KEY}",
    "Content-Type": "application/json"
}

def fetch_closed_deals():
    """Fetches recently won deals from the CRM API."""
    try:
        logging.info("Fetching closed-won deals from CRM...")
        response = requests.get(CRM_URL, headers=crm_headers, timeout=10)
        
        # Raise an exception for 4xx or 5xx HTTP status codes
        response.raise_for_status() 
        
        return response.json().get("deals", [])
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to fetch CRM data: {e}")
        return []

def create_invoice(deal):
    """Payloads deal data into the Invoicing API to generate a new invoice."""
    # Transform CRM data structure into the Invoicing platform's expected format
    payload = {
        "client_email": deal.get("customer_email"),
        "amount_due": deal.get("deal_value"),
        "currency": "USD",
        "reference_id": f"CRM-{deal.get('id')}",
        "description": f"Automated invoice for project: {deal.get('project_name')}"
    }
    
    try:
        logging.info(f"Generating invoice for {payload['client_email']}...")
        response = requests.post(INVOICE_URL, headers=invoice_headers, json=payload, timeout=10)
        
        if response.status_code == 201:
            logging.info(f"Successfully created invoice ID: {response.json().get('invoice_id')}")
            return True
        else:
            logging.warning(f"Invoice creation rejected with status {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Network error while connecting to Invoicing API: {e}")
        return False

def main():
    """Main execution block."""
    deals = fetch_closed_deals()
    
    if not deals:
        logging.info("No new closed-won deals found. Exiting.")
        return

    success_count = 0
    for deal in deals:
        # Prevent double-billing by checking a custom system flag if available
        if deal.get("already_invoiced") is True:
            continue
            
        success = create_invoice(deal)
        if success:
            success_count += 1
            
    logging.info(f"Automation sequence finished. Processed {success_count} invoices successfully.")

if __name__ == "__main__":
    main()
