import xml.etree.ElementTree as ET
from fastapi import FastAPI, Request, Response

app = FastAPI(title="Workday Recruiting Mock SOAP Server")

# Mock Database of Applicants
APPLICANTS = {
    "APP-101": {
        "id": "APP-101",
        "first_name": "John",
        "last_name": "Doe",
        "job_app_id": "JOB_APP-201",
        "req_id": "REQ-501",
        "stage": "Screen"
    },
    "APP-102": {
        "id": "APP-102",
        "first_name": "Jane",
        "last_name": "Smith",
        "job_app_id": "JOB_APP-202",
        "req_id": "REQ-502",
        "stage": "Interview"
    },
    "APP-103": {
        "id": "APP-103",
        "first_name": "Alice",
        "last_name": "Johnson",
        "job_app_id": "JOB_APP-203",
        "req_id": "REQ-503",
        "stage": "Offer"
    }
}

def generate_soap_response(applicants_list: list) -> str:
    """Generates the SOAP XML response containing the list of applicants."""
    applicants_xml = ""
    for app_data in applicants_list:
        applicants_xml += f"""
                <wd:Applicant>
                    <wd:Applicant_Reference>
                        <wd:ID wd:type="Applicant_ID">{app_data['id']}</wd:ID>
                    </wd:Applicant_Reference>
                    <wd:Applicant_Data>
                        <wd:Personal_Information>
                            <wd:Name_Data>
                                <wd:Legal_Name_Data>
                                    <wd:First_Name>{app_data['first_name']}</wd:First_Name>
                                    <wd:Last_Name>{app_data['last_name']}</wd:Last_Name>
                                </wd:Legal_Name_Data>
                            </wd:Name_Data>
                        </wd:Personal_Information>
                        <wd:Job_Application_Data>
                            <wd:Job_Application_Reference>
                                <wd:ID wd:type="Job_Application_ID">{app_data['job_app_id']}</wd:ID>
                            </wd:Job_Application_Reference>
                            <wd:Job_Requisition_Reference>
                                <wd:ID wd:type="Job_Requisition_ID">{app_data['req_id']}</wd:ID>
                            </wd:Job_Requisition_Reference>
                            <wd:Job_Application_Stage_Reference>
                                <wd:ID wd:type="Recruiting_Stage_ID">{app_data['stage']}</wd:ID>
                            </wd:Job_Application_Stage_Reference>
                        </wd:Job_Application_Data>
                    </wd:Applicant_Data>
                </wd:Applicant>"""

    total = len(applicants_list)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wd="urn:com.workday/bsvc">
    <soapenv:Body>
        <wd:Get_Applicants_Response wd:version="v46.1">
            <wd:Response_Results>
                <wd:Total_Results>{total}</wd:Total_Results>
                <wd:Total_Pages>1</wd:Total_Pages>
                <wd:Page_Results>{total}</wd:Page_Results>
                <wd:Page>1</wd:Page>
            </wd:Response_Results>
            <wd:Response_Data>{applicants_xml}
            </wd:Response_Data>
        </wd:Get_Applicants_Response>
    </soapenv:Body>
</soapenv:Envelope>
"""

@app.post("/ccx/service/tenant/Recruiting/v46.1")
async def handle_soap_request(request: Request):
    body = await request.body()
    requested_ids = []

    if body:
        try:
            root = ET.fromstring(body)
            # Find ID tags with wd:type="Applicant_ID" or matching the schema
            # We search for elements tag ending in 'ID' and attribute 'type' == 'Applicant_ID'
            # Note: handle namespaces
            for elem in root.iter():
                # Extract local tag name
                local_tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
                if local_tag == 'ID':
                    # Check if it has type="Applicant_ID"
                    attrib_type = None
                    for key, val in elem.attrib.items():
                        if key.split('}')[-1] == 'type':
                            attrib_type = val
                            break
                    if attrib_type == 'Applicant_ID' and elem.text:
                        requested_ids.append(elem.text.strip())
        except Exception as e:
            # Fall back to returning all if parsing error occurs
            print(f"XML Parsing Exception: {e}")

    # Determine applicants to return
    result_list = []
    if requested_ids:
        for app_id in requested_ids:
            if app_id in APPLICANTS:
                result_list.append(APPLICANTS[app_id])
    else:
        result_list = list(APPLICANTS.values())

    soap_xml = generate_soap_response(result_list)
    return Response(content=soap_xml, media_type="application/xml")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
