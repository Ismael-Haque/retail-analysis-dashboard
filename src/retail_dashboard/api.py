from flask import Flask, jsonify, request

from .analytics import get_filtered_data
from .llm import create_plan, execute_plan

server = Flask(__name__)

@server.get("/api/health")
def health():
    return jsonify({"status": "ok"})

@server.get("/api/filters")
def filters():
    df = get_filtered_data()
    return jsonify({
        "regions": sorted(df["region"].dropna().unique().tolist()),
        "categories": sorted(df["category"].dropna().unique().tolist()),
        "min_date": df["order_date"].min().date().isoformat(),
        "max_date": df["order_date"].max().date().isoformat(),
    })

@server.post("/api/llm-analysis")
def llm_analysis():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"error": "Please enter an analysis question."}), 400
    if len(question) > 1000:
        return jsonify({"error": "Question is too long (maximum 1000 characters)."}), 400
    try:
        plan = create_plan(question)
        result = execute_plan(plan, payload.get("filters") or {})
        return jsonify(result)
    except Exception as exc:
        # Keep server internals out of the response; the app remains usable without the LLM.
        server.logger.exception("LLM analytics request failed")
        return jsonify({"error": str(exc)}), 503
