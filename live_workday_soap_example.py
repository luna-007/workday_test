import requests
import xml.etree.ElementTree as ET

class WorkdayRecruitingClient:
    """Client class to handle interactions with the Workday Recruiting SOAP API."""
    
    def __init__(self, host: str, tenant: str, username: str, password: str, version: str = "v46.1"):
        self.host = host
        self.tenant = tenant
        self.username = username
        self.password = password
        self.version = version
        self.endpoint_url = f"https://{self.host}/ccx/service/{self.tenant}/Recruiting/{self.version}"

    def build_get_applicants_payload(self, applicant_ids: list = None) -> str:
        """Dynamically constructs the Get_Applicants SOAP envelope with WS-Security headers."""
        references_xml = ""
        if applicant_ids:
            references_xml += "            <wd:Request_References>\n"
            for app_id in applicant_ids:
                references_xml += f"""                <wd:Applicant_Reference>
                    <wd:ID wd:type="Applicant_ID">{app_id}</wd:ID>
                </wd:Applicant_Reference>\n"""
            references_xml += "            </wd:Request_References>"

        return f"""<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope 
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" 
    xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd"
    xmlns:wd="urn:com.workday/bsvc">
    <soapenv:Header>
        <wsse:Security>
            <wsse:UsernameToken>
                <wsse:Username>{self.username}@{self.tenant}</wsse:Username>
                <wsse:Password>{self.password}</wsse:Password>
            </wsse:UsernameToken>
        </wsse:Security>
    </soapenv:Header>
    <soapenv:Body>
        <wd:Get_Applicants_Request wd:version="{self.version}">
{references_xml}
            <wd:Response_Group>
                <wd:Include_Personal_Information>true</wd:Include_Personal_Information>
            </wd:Response_Group>
        </wd:Get_Applicants_Request>
    </soapenv:Body>
</soapenv:Envelope>
"""

    def parse_applicants_response(self, xml_string: str) -> list:
        """Parses the SOAP XML response and extracts applicant info into a list of dictionaries."""
        try:
            root = ET.fromstring(xml_string)
        except ET.ParseError as e:
            raise ValueError(f"Failed to parse XML response: {e}")

        namespaces = {'wd': 'urn:com.workday/bsvc'}

        # Check for SOAP fault
        fault_code = root.find(".//soapenv:Fault/faultcode", {'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/'})
        if fault_code is not None:
            fault_string = root.find(".//soapenv:Fault/faultstring", {'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/'})
            raise RuntimeError(f"SOAP Fault: {fault_code.text} - {fault_string.text if fault_string is not None else ''}")

        applicants = root.findall(".//wd:Applicant", namespaces)
        parsed_results = []

        for applicant in applicants:
            app_id_node = applicant.find(".//wd:Applicant_Reference/wd:ID", namespaces)
            first_name_node = applicant.find(".//wd:Personal_Information//wd:First_Name", namespaces)
            last_name_node = applicant.find(".//wd:Personal_Information//wd:Last_Name", namespaces)
            
            stage_node = applicant.find(".//wd:Job_Application_Data/wd:Job_Application_Stage_Reference/wd:ID[@wd:type='Recruiting_Stage_ID']", namespaces)
            if stage_node is None:
                stage_node = applicant.find(".//wd:Job_Application_Stage_Reference/wd:ID", namespaces)

            parsed_results.append({
                "id": app_id_node.text if app_id_node is not None else None,
                "first_name": first_name_node.text if first_name_node is not None else "",
                "last_name": last_name_node.text if last_name_node is not None else "",
                "stage": stage_node.text if stage_node is not None else "N/A"
            })

        return parsed_results

    def fetch_applicants(self, applicant_ids: list = None) -> list:
        """Sends the request to the Workday Recruiting endpoint and returns parsed applicant data."""
        payload = self.build_get_applicants_payload(applicant_ids)
        headers = {
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": ""
        }
        
        response = requests.post(self.endpoint_url, data=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        return self.parse_applicants_response(response.text)

# Example Usage
if __name__ == "__main__":
    # Configure with your live tenant details
    client = WorkdayRecruitingClient(
        host="wd5-services1.workday.com",
        tenant="your_tenant_name",
        username="isu_recruiting_api",
        password="YourSecurePassword123"
    )

    print("--- Fetching Specific Applicant (APP-102) ---")
    try:
        # Fetching data using client object
        results = client.fetch_applicants(applicant_ids=["APP-102"])
        for applicant in results:
            print(f"ID: {applicant['id']}")
            print(f"Name: {applicant['first_name']} {applicant['last_name']}")
            print(f"Stage: {applicant['stage']}\n")
    except Exception as e:
        print(f"Error fetching applicant data: {e}")
