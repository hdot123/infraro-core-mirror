== M-CAP ==
  consumer=M-EVO path=src/infra_core/engine/inflight_cap.py face=module-level api provider_owner=M-CAP [OK]
== M-EVO ==
  consumer=M-CAP path=src/infra_core/engine/evolution_utils.py face=module-level api provider_owner=M-EVO [OK]
  consumer=M-HOOK path=src/infra_core/engine/evolution_utils.py face=module-level api provider_owner=M-EVO [OK]
== M-HOOK ==
  consumer=M-CAP path=src/infra_core/engine/extract_anchor.py face=symbols-level api provider_owner=M-HOOK [OK]

cross-check verdict: ALL-MATCH
