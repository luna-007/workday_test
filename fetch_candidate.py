import requests
import xml.etree.ElementTree as ET

def xml_to_dict(element):
    """
    Recursively converts an XML element and its children into a nested Python dictionary,
    stripping XML namespaces for cleaner readability.
    """
    tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag
    result = {}
    
    # Extract attributes (e.g., @type, @Descriptor)
    if element.attrib:
        result['@attributes'] = {k.split('}')[-1]: v for k, v in element.attrib.items()}
        
    # Process child elements
    children = list(element)
    if children:
        for child in children:
            child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
            child_dict = xml_to_dict(child)
            
            # If the child tag already exists, turn it into a list (for arrays like Job_Application_Data)
            if child_tag in result:
                if not isinstance(result[child_tag], list):
                    result[child_tag] = [result[child_tag]]
                result[child_tag].append(child_dict)
            else:
                result[child_tag] = child_dict
    else:
        # If there are no children, return the text content
        text = element.text.strip() if element.text else ""
        if text:
            if result:  # If the element has attributes AND text
                result['#text'] = text
            else:
                return text
                
    return result


def fetch_candidate_details(candidate_id: str, host: str, tenant: str, username: str, password: str, version: str = "v46.1") -> dict:
    """
    Fetches all candidate/applicant fields from Workday Recruiting by Candidate_ID.
    
    Returns:
        A dictionary containing all returned candidate fields, or None if not found.
    """
    endpoint_url = f"https://{host}/ccx/service/{tenant}/Recruiting/{version}"
    
    # Omit Response_Group in the request body because, as per Workday schema:
    # "If no response group is provided in the request, then all groups will be returned."
    soap_request = f"""<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope 
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" 
    xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd"
    xmlns:wd="urn:com.workday/bsvc">
    <soapenv:Header>
        <wsse:Security>
            <wsse:UsernameToken>
                <wsse:Username>{username}@{tenant}</wsse:Username>
                <wsse:Password>{password}</wsse:Password>
            </wsse:UsernameToken>
        </wsse:Security>
    </soapenv:Header>
    <soapenv:Body>
        <wd:Get_Candidates_Request wd:version="{version}">
            <wd:Request_References>
                <wd:Candidate_Reference>
                    <wd:ID wd:type="Candidate_ID">{candidate_id}</wd:ID>
                </wd:Candidate_Reference>
            </wd:Request_References>
        </wd:Get_Candidates_Request>
    </soapenv:Body>
</soapenv:Envelope>
"""

    headers = {
        "Content-Type": "text/xml; charset=utf-8",
        "SOAPAction": ""
    }
    
    # 1. Send request
    response = requests.post(endpoint_url, data=soap_request, headers=headers, timeout=30)
    response.raise_for_status()
    
    # 2. Parse SOAP response structure
    root = ET.fromstring(response.text)
    namespaces = {'wd': 'urn:com.workday/bsvc'}
    
    # Check for faults
    fault_code = root.find(".//soapenv:Fault/faultcode", {'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/'})
    if fault_code is not None:
        fault_string = root.find(".//soapenv:Fault/faultstring", {'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/'})
        raise RuntimeError(f"SOAP Fault: {fault_code.text} - {fault_string.text if fault_string is not None else ''}")

    # 3. Locate the candidate node
    candidate_node = root.find(".//wd:Candidate", namespaces)
    if candidate_node is None:
        return {}
        
    # 4. Convert candidate XML subtree to Python dictionary
    return xml_to_dict(candidate_node)


# Example Usage
if __name__ == "__main__":
    import pprint
    
    # Configure with your live tenant details
    HOST = "wd5-services1.workday.com"
    TENANT = "your_tenant_name"
    USERNAME = "isu_recruiting_api"
    PASSWORD = "YourSecurePassword123"
    CANDIDATE_ID = "APP-102"
    
    print(f"Fetching details for Candidate: {CANDIDATE_ID}...")
    try:
        candidate_data = fetch_candidate_details(
            candidate_id=CANDIDATE_ID,
            host=HOST,
            tenant=TENANT,
            username=USERNAME,
            password=PASSWORD
        )
        print("\n--- Candidate Details Dict ---")
        pprint.pprint(candidate_data)
    except Exception as e:
        print(f"Error: {e}")
