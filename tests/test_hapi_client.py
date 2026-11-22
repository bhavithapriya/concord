from unittest.mock import Mock

from fhir.hapi_client import HAPI_FHIR_BASE_URL, get_patient


def test_get_patient_reads_and_returns_hapi_resource(monkeypatch):
    patient = {
        "resourceType": "Patient",
        "id": "hapi-patient-123",
    }
    response = Mock()
    response.json.return_value = patient
    get = Mock(return_value=response)
    monkeypatch.setattr("fhir.hapi_client.requests.get", get)

    result = get_patient("hapi-patient-123")

    assert result == patient
    response.raise_for_status.assert_called_once_with()
    get.assert_called_once_with(
        f"{HAPI_FHIR_BASE_URL}/Patient/hapi-patient-123",
        headers={"Accept": "application/fhir+json"},
        timeout=30,
    )
