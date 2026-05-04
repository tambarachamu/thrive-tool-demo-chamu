import os
from typing import Dict, Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Optional: only needed if you turn MOCK_MODE off.
try:
    from openai import OpenAI, AzureOpenAI
except Exception:
    OpenAI = None
    AzureOpenAI = None


PILLARS = [
    ("leadership", "Pillar 1: Government leadership & coordination"),
    ("financing", "Pillar 2: Financing"),
    ("integration", "Pillar 3: Integration"),
    ("guidelines", "Pillar 4: Guidelines & tools"),
    ("capacity", "Pillar 5: Capacity-building"),
    ("delivery", "Pillar 6: Service delivery"),
    ("mel", "Pillar 7: Monitoring, evaluation & learning"),
    ("care", "Pillar 8: Care for peer providers"),
]

STAGES = {
    1: "Stage 1 – Early / ad hoc",
    2: "Stage 2 – Emerging / defined",
    3: "Stage 3 – Established / consistent",
    4: "Stage 4 – Optimised / scaled",
}


def clamp_stage(v) -> int:
    try:
        n = int(v)
    except Exception:
        return 1
    return max(1, min(4, n))


def maturity_label(stage: int) -> str:
    return STAGES.get(clamp_stage(stage), f"Stage {clamp_stage(stage)}")


def heuristic_analysis(payload: Dict[str, Any]) -> str:
    country = payload.get("country") or "(country)"
    period = payload.get("period") or "(period)"
    pillars = payload.get("pillars") or {}
    risks = (payload.get("crossCuttingRisks") or "").strip()
    notes = (payload.get("notes") or "").strip()

    items = []
    for key, label in PILLARS:
        p = pillars.get(key) or {}
        cur = clamp_stage(p.get("current", 1))
        tgt = clamp_stage(p.get("target", cur))
        gap = max(0, tgt - cur)
        items.append({
            "key": key,
            "label": label,
            "cur": cur,
            "tgt": tgt,
            "gap": gap,
            "actions": (p.get("actions") or "").strip(),
            "owner": (p.get("owner") or "").strip(),
            "due": (p.get("due") or "").strip(),
        })

    avg = sum(i["cur"] for i in items) / len(items)
    biggest = sorted(items, key=lambda x: x["gap"], reverse=True)[:3]
    strengths = [i for i in items if i["cur"] >= 3][:3]
    quickwins = [i for i in items if i["gap"] >= 1 and i["actions"]][:3]

    out = []
    out.append(f"Thrive95 staging summary for {country} – {period}.")
    out.append(f"Overall current maturity averages ~Stage {avg:.1f} across the 8 pillars.")

    if strengths:
        out.append("
Strengths (pillars currently ≥ Stage 3):")
        for s in strengths:
            out.append(f"• {s['label']} is at {maturity_label(s['cur'])}.")
    else:
        out.append("
No pillars are currently at Stage 3+; prioritise foundational system-building.")

    out.append("
Highest priority gaps (largest jump needed to reach target):")
    for g in biggest:
        out.append(f"• {g['label']}: current {maturity_label(g['cur'])} → target {maturity_label(g['tgt'])} (gap: {g['gap']}).")

    if quickwins:
        out.append("
Quick wins (actions already drafted):")
        for q in quickwins:
            owner = f" | Owner: {q['owner']}" if q['owner'] else ""
            due = f" | Due: {q['due']}" if q['due'] else ""
            out.append(f"• {q['label']}: {q['actions']}{owner}{due}")

    if risks:
        out.append("
Cross-cutting risks / blockers to monitor:")
        out.append(risks)

    if notes:
        out.append("
Additional notes:")
        out.append(notes)

    out.append("
Suggested next steps:")
    out.append("1) Validate staging scores with a multi-stakeholder review team.")
    out.append("2) Convert top 3 gap pillars into 30–60 day action plans (deliverables, owners, dates).")
    out.append("3) Schedule a follow-up review cycle and track actions consistently.")

    return "
".join(out)


def llm_analysis(payload: Dict[str, Any]) -> str:
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    system_prompt = (
        "You are an expert in systems-strengthening and government programme scale-up for peer-provider HIV services. "
        "Given a Thrive95 staging assessment (8 pillars with current/target maturity plus actions/owners/timelines), "
        "produce a concise, professional analysis for a national review team. "
        "Focus on: top strengths, top gaps, cross-cutting bottlenecks, and a prioritised 30/60/90-day plan. "
        "Do not invent data that is not present in the input." 
    )

    user_prompt = (
        "Analyze this Thrive95 staging assessment JSON.

"
        + str(payload)
        + "

Output format:
"
        "1) Executive summary (5-7 lines)
"
        "2) Strengths
"
        "3) Priority gaps
"
        "4) Cross-cutting risks
"
        "5) 30/60/90-day action plan (with owners and dates where provided)"
    )

    if provider == "azure":
        if AzureOpenAI is None:
            raise RuntimeError("openai package not available")
        client = AzureOpenAI(
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
        )
        deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]
        resp = client.chat.completions.create(
            model=deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content

    # Default: OpenAI
    if OpenAI is None:
        raise RuntimeError("openai package not available")
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )
    return resp.choices[0].message.content


class PillarInput(BaseModel):
    current: int = Field(ge=1, le=4)
    target: int = Field(ge=1, le=4)
    actions: str = ""
    owner: str = ""
    due: str = ""


class AnalyzeRequest(BaseModel):
    country: str = ""
    period: str = ""
    pillars: Dict[str, PillarInput] = Field(default_factory=dict)
    crossCuttingRisks: str = ""
    notes: str = ""


app = FastAPI(title="Thrive95 Tool Sample")
app.mount("/", StaticFiles(directory="static", html=True), name="static")


@app.get("/tool.html", response_class=HTMLResponse)
def tool_page():
    with open(os.path.join("static", "tool.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    payload = req.model_dump()
    mock = os.getenv("MOCK_MODE", "true").lower() in ("1", "true", "yes")
    if mock:
        return {"analysis": heuristic_analysis(payload)}

    return {"analysis": llm_analysis(payload)}
