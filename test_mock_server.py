import requests
import xml.etree.ElementTree as ET

URL = "http://127.0.0.1:8000/ccx/service/tenant/Recruiting/v46.1"

# Request template for all applicants
SOAP_ALL_REQUEST = """<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wd="urn:com.workday/bsvc">
    <soapenv:Body>
        <wd:Get_Applicants_Request wd:version="v46.1">
            <!-- No filter reference to get all -->
        </wd:Get_Applicants_Request>
    </soapenv:Body>
</soapenv:Envelope>
"""

# Request template for a single specific applicant ID
SOAP_SINGLE_REQUEST = """<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wd="urn:com.workday/bsvc">
    <soapenv:Body>
        <wd:Get_Applicants_Request wd:version="v46.1">
            <wd:Request_References>
                <wd:Applicant_Reference>
                    <wd:ID wd:type="Applicant_ID">APP-102</wd:ID>
                </wd:Applicant_Reference>
            </wd:Request_References>
        </wd:Get_Applicants_Request>
    </soapenv:Body>
</soapenv:Envelope>
"""

def print_response_details(response_text: str):
    root = ET.fromstring(response_text)
    namespaces = {'wd': 'urn:com.workday/bsvc'}
    
    # Print results details
    total_results = root.find(".//wd:Total_Results", namespaces)
    if total_results is not None:
        print(f"Total Results Found: {total_results.text}")

    # Print details for each applicant
    applicants = root.findall(".//wd:Applicant", namespaces)
    for index, applicant in enumerate(applicants, 1):
        app_id = applicant.find(".//wd:Applicant_Reference/wd:ID", namespaces)
        first_name = applicant.find(".//wd:Personal_Information//wd:First_Name", namespaces)
        last_name = applicant.find(".//wd:Personal_Information//wd:Last_Name", namespaces)
        job_app_id = applicant.find(".//wd:Job_Application_Reference/wd:ID", namespaces)
        req_id = applicant.find(".//wd:Job_Requisition_Reference/wd:ID", namespaces)
        stage = applicant.find(".//wd:Job_Application_Stage_Reference/wd:ID", namespaces)

        print(f"\n[Applicant #{index}]")
        print(f"  ID: {app_id.text if app_id is not None else 'N/A'}")
        print(f"  Name: {first_name.text if first_name is not None else ''} {last_name.text if last_name is not None else ''}")
        print(f"  Job App ID: {job_app_id.text if job_app_id is not None else 'N/A'}")
        print(f"  Requisition ID: {req_id.text if req_id is not None else 'N/A'}")
        print(f"  Current Stage: {stage.text if stage is not None else 'N/A'}")

def main():
    print("--- Test 1: Fetching All Applicants ---")
    headers = {"Content-Type": "text/xml"}
    try:
        r = requests.post(URL, data=SOAP_ALL_REQUEST, headers=headers)
        if r.status_code == 200:
            print_response_details(r.text)
        else:
            print(f"Failed with status: {r.status_code}")
    except Exception as e:
        print(f"Request failed: {e}")

    print("\n--- Test 2: Fetching Specific Applicant APP-102 ---")
    try:
        r = requests.post(URL, data=SOAP_SINGLE_REQUEST, headers=headers)
        if r.status_code == 200:
            print_response_details(r.text)
        else:
            print(f"Failed with status: {r.status_code}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    main()
