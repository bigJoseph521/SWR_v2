
def worker_bundle_dict_from_runtime_context_response(
    rc: Mapping[str, Any],
    *,
    identity: Mapping[str, Any],
) -> dict[str, Any]:
    """
    Merge SDS :class:`DeploymentRuntimeContextResponseData` JSON with runtime identity from env.

    ``identity`` must include ``runtime_id``. ``strategy_version_id`` may come from the response
    (preferred when present) or from ``identity`` / ``SWR_STRATEGY_VERSION_ID``.
    """
    out: dict[str, Any] = dict(identity)

    sv_rc = str(rc.get("strategy_version_id") or "").strip()
    if sv_rc:
        out["strategy_version_id"] = sv_rc

    account_id = str(rc.get("account_id") or "").strip()
    if account_id:
        out["account_id"] = account_id

    mode = str(rc.get("mode") or "").strip()
    if mode:
        out["mode"] = mode

    entrypoint = str(rc.get("entrypoint") or "").strip()
    if entrypoint:
        out["entrypoint"] = entrypoint

    artifact_uri = str(rc.get("artifact_uri") or "").strip()
    if artifact_uri:
        out["artifact_uri"] = artifact_uri

    digest = rc.get("artifact_digest")
    if isinstance(digest, str) and digest.strip():
        out["artifact_digest"] = digest.strip()

    corr = str(rc.get("correlation_id") or "").strip()
    if corr:
        out["correlation_id"] = corr

    job_id = str(rc.get("job_id") or "").strip()
    if job_id:
        out["job_id"] = job_id

    params: dict[str, Any] = {}
    sp = rc.get("strategy_params")
    if isinstance(sp, dict):
        params.update(sp)
        if sp:
            out["strategy_params"] = dict(sp)

    bt = str(rc.get("bar_timeframe") or "").strip()
    if bt:
        params["bar_timeframe"] = bt

    feeds = _data_source_to_feed_list(rc.get("data_source"))
    if feeds:
        params["data_source"] = feeds

    sym = rc.get("symbol")
    if isinstance(sym, str) and sym.strip():
        params["symbol"] = sym.strip()

    inst = str(rc.get("instrument_id") or "").strip()
    if inst:
        params["instrument_id"] = inst

    if params:
        out["parameters"] = params

    initial_cash = rc.get("initial_cash")
    if isinstance(initial_cash, dict):
        amount = initial_cash.get("amount")
        currency = initial_cash.get("currency")
        if amount is not None and currency is not None:
            out["initial_cash"] = {
                "amount": str(amount).strip(),
                "currency": str(currency).strip(),
            }

    return out