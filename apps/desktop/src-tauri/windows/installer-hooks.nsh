!macro NSIS_HOOK_POSTINSTALL
  ReadEnvStr $0 "VETMED_SKIP_SERVER_SETUP"
  StrCmp $0 "1" vetmed_setup_hook_done

  DetailPrint "Searching for an existing Vet med clinic server on this Private LAN..."
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\server-package\scripts\discover-and-join-clinic.ps1"' $1
  StrCmp $1 "0" vetmed_setup_client_ready
  StrCmp $1 "10" vetmed_setup_no_server
  MessageBox MB_OK|MB_ICONSTOP "Vet med could not safely complete network discovery (exit code $1). No new clinic database was created. Check that the network is Private and retry setup."
  Goto vetmed_setup_hook_done

  vetmed_setup_no_server:
    MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON1 "No existing Vet med server replied on this Private network.$\r$\n$\r$\nYes: this is the first/main PC, so install PostgreSQL 17 and create the clinic server here.$\r$\nNo: this clinic already has a server that does not support automatic discovery; join it using its existing clinic ZIP." IDYES vetmed_setup_host IDNO vetmed_setup_client

  vetmed_setup_host:
    DetailPrint "Setting up the first Vet med clinic server..."
    ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\server-package\scripts\first-run-local-server.ps1" -PackageRoot "$INSTDIR\resources\server-package"' $1
    StrCmp $1 "0" vetmed_setup_host_done
    MessageBox MB_OK|MB_ICONSTOP "The desktop app was installed, but first-server setup did not complete. Check C:\ProgramData\VetMed\setup.log. No clinic release was published."
    Goto vetmed_setup_hook_done

  vetmed_setup_host_done:
    MessageBox MB_OK|MB_ICONINFORMATION "The Vet med clinic server is ready. Open Vet med on this PC to create the first manager account once. Other PCs can now discover and join this server automatically."
    IfFileExists "$INSTDIR\Vet med.exe" 0 vetmed_setup_hook_done
    Exec '"$INSTDIR\Vet med.exe"'
    Goto vetmed_setup_hook_done

  vetmed_setup_client:
    DetailPrint "Opening the secure manual clinic join flow..."
    ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\server-package\scripts\join-clinic.ps1" -Interactive' $1
    StrCmp $1 "10" vetmed_setup_client_ready
    StrCmp $1 "0" vetmed_setup_client_ready
    MessageBox MB_OK|MB_ICONEXCLAMATION "Clinic connection was not completed. No local clinic database was created. Retry using the verified clinic join ZIP."

  vetmed_setup_client_ready:
    IfFileExists "$INSTDIR\Vet med.exe" 0 vetmed_setup_hook_done
    Exec '"$INSTDIR\Vet med.exe"'
  vetmed_setup_hook_done:
!macroend
