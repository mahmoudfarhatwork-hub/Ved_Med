from __future__ import annotations

from pathlib import Path


def _first_run_script() -> str:
    repository_root = Path(__file__).resolve().parents[3]
    path = repository_root / "scripts" / "first-run-local-server.ps1"
    return path.read_text(encoding="utf-8")


def test_postgres_installer_credentials_are_written_to_a_protected_option_file():
    script = _first_run_script()
    assert "postgres-install-options.ini" in script
    assert "Set-RestrictedAcl -Path $postgresOptionFile" in script
    assert "superpassword=$pgSuperPassword" in script
    assert "servicepassword=$pgServicePassword" in script
    assert '--override ("--optionfile " + $postgresOptionFile)' in script
    assert "--superpassword $pgSuperPassword" not in script
    assert "--servicepassword $pgServicePassword" not in script
    assert "Remove-Item -LiteralPath $postgresOptionFile" in script


def test_local_setup_requires_postgresql_17_client_and_server():
    script = _first_run_script()
    assert r"$psqlClientVersion -notmatch '\(PostgreSQL\)\s+17\.'" in script
    assert "SHOW server_version_num" in script
    assert "[int]$serverVersionText -lt 170000" in script
    assert "[int]$serverVersionText -ge 180000" in script


def test_local_setup_checks_application_database_owner_and_login():
    script = _first_run_script()
    assert "SELECT pg_get_userbyid(datdba)" in script
    assert "$dbOwner -cne 'vetmed'" in script
    assert "-U vetmed -d vetmed" in script
    assert "SELECT current_user" in script


def test_local_setup_does_not_replace_a_partial_clinic_ca_automatically():
    script = _first_run_script()
    assert "$certificatePresent -notcontains $true" in script
    assert "$certificatePresent -contains $false" in script
    assert "avoid silently replacing the clinic CA" in script


def _join_clinic_script() -> str:
    repository_root = Path(__file__).resolve().parents[3]
    path = repository_root / "scripts" / "join-clinic.ps1"
    return path.read_text(encoding="utf-8")


def test_join_client_is_marked_ready_only_after_successful_api_probe():
    script = _join_clinic_script()
    assert "$apiReady = $false" in script
    assert "$apiReady = $true" in script
    assert "if ($Health.status -eq 'ready')" in script
    assert "if ($apiReady)" in script
    assert "[CONFIGURED - NOT VERIFIED]" in script
    assert "exit 2" in script
    assert script.index("if ($apiReady)") < script.index("[READY]")


def test_local_setup_removes_sensitive_sql_file_even_when_psql_fails():
    script = _first_run_script()
    assert "try {\n    Invoke-Psql -Arguments" in script
    assert "finally {\n    Remove-Item -LiteralPath $sqlFile -Force -ErrorAction SilentlyContinue\n}" in script


def _api_task_script() -> str:
    repository_root = Path(__file__).resolve().parents[3]
    path = repository_root / "scripts" / "install-api-task.ps1"
    return path.read_text(encoding="utf-8")


def test_local_api_task_uses_restricted_local_service_not_localsystem():
    script = _api_task_script()
    assert "$ServiceSid = '*S-1-5-19'" in script
    assert "NT AUTHORITY\\LOCAL SERVICE" in script
    assert "-RunLevel Limited" in script
    assert "-UserId 'NT AUTHORITY\\LOCAL SERVICE'" in script
    assert "-UserId 'NT AUTHORITY\\SYSTEM'" not in script


def test_api_service_has_scoped_file_permissions_and_cannot_read_ca_signing_key():
    script = _api_task_script()
    assert '$Server /grant "${ServiceSid}:(OI)(CI)RX"' in script
    assert '$DataDir /grant "${ServiceSid}:(OI)(CI)M"' in script
    assert "vetmed-root-ca.key.pem" in script
    assert '/deny "${ServiceSid}:R"' in script
    assert "VetMed API LocalService identity" in script
