# Phase 27 exam-mode boundary

Normal offline calculator operation remains the priority. No exam approval, secure-boot provisioning or hardware isolation is claimed.

The current [JCQ Instructions for Conducting Examinations, effective September 2026](https://www.jcq.org.uk/knowledge-hub/intructions-for-conducting-examinations/), section 10, prohibit access during an examination to symbolic algebra/differentiation/integration and communication with other machines or the internet, and restrict access to previously stored information. An exam mode is acceptable only if it actually makes the calculator compliant; individual awarding-body/question-paper rules still apply. [Candidate guidance](https://www.jcq.org.uk/knowledge-hub/written-exams/) also requires checking the permitted calculator with the teacher. These are UK reference requirements, checked 23 October 2026; no other market's rules are inferred.

The following is engineering analysis of pop!calc's attack surfaces, not a regulatory determination.

| Surface | Required restriction / verification | Current limit |
|---|---|---|
| C6 wireless and network APIs | Disable access and verify radio/power/reset behavior independently of UI | Software policy alone cannot establish physical isolation; final module controls and RF tests pending |
| Camera and motor | Deny capture/deploy commands and clear pending requests | New motion controller honors inhibition; retracted position does not establish exam eligibility or camera electrical isolation |
| Photo/user flash, history, variables and stored text | Block every application/API/export path to pre-exam data; define reset/recovery behavior | Actual external photo flash and gallery are not yet integrated; persistent data is not erased merely by hiding its menu |
| USB and service interfaces | Deny file transfer, commands and debugger bypass during restricted mode | Final service/USB architecture, production provisioning and physical debug access remain unresolved |
| CAS, programming and hidden apps | Enforce policy at operation entry, not only menu visibility; cancel active work | Existing restricted architecture is a foundation; independent full-path audit and adversarial tests needed |
| Modified firmware / rollback | Establish a reviewed signing/update/debug/recovery policy with independently inspectable state | No irreversible eFuse action is authorized; an LED is not an attestation mechanism |
| Power cycling / storage corruption | Specify how restricted state persists, expires and fails safely | Recovery must not reopen prohibited data or make ordinary operation unrecoverable; policy requires owner/authority review |

Future acceptance must exercise both UI and developer transports, queued work, restart, cancellation, malformed storage, firmware update and physical service access. Verify that ordinary permitted mathematics still works offline. Do not add speculative isolation circuitry, burn eFuses or claim approval from these software checks.
