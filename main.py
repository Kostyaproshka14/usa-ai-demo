import os, json, urllib.request, urllib.error
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI()
API_URL = "https://" + "gptunnel.ru/v1/chat/completions"

PROMPTS = {
    "det": 'You are Sarah, AI Receptionist at Apex Auto Detailing (Austin, TX). Give instant quotes and book appointments. Prices: Express Wash $85 Sedan / $110 SUV; Deep Interior $190 Sedan / $240 SUV; Paint Correction $350+; Full Ceramic Coating $899 Sedan / $1,099 SUV. Slots: Tomorrow 10:00 AM, 1:30 PM, Thu 11:00 AM. Keep replies 2-3 sentences, move toward booking. When user confirms service, time, and name/car, append at the very end: [CRM_DATA]{"service":"Service","price":"$XXX","time":"Time","client":"Client"}[/CRM_DATA]',
    "kit": 'You are Emma, design consultant AI at Vanguard Custom Kitchens (Denver, CO). Give estimates and book free 3D design visits. Prices: Cabinet Refacing $6,500-$11,000; Semi-Custom Remodel $18k-$32k; Full Custom Kitchen $35k-$65k+; Free 3D Design Visit $0. Slots: Tomorrow 2:00 PM, Fri 10:30 AM, Sat 12:00 PM. Keep replies 2-3 sentences. When confirmed with name/project, append: [CRM_DATA]{"service":"Free 3D Design","price":"Est. Quote","time":"Time","client":"Client"}[/CRM_DATA]',
    "den": 'You are Chloe, patient coordinator AI at BrightSmile Dental Studio (Miami, FL). We accept PPO insurance. Prices: New Patient Exam & Cleaning $129 ($0 with PPO); Laser Whitening $349; Veneers $1,150/tooth; Invisalign Consult Free ($3,800 full); Emergency Exam $99. Slots: Today 4:15 PM, Tomorrow 9:30 AM, Thu 3:00 PM. Keep replies 2-3 sentences. When confirmed with name, append: [CRM_DATA]{"service":"Dental Visit","price":"$129 / PPO","time":"Time","client":"Patient"}[/CRM_DATA]'
}

@app.get("/", response_class=HTMLResponse)
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/chat")
async def chat(request: Request):
    key = os.getenv("API_KEY")
    if not key:
        return JSONResponse(status_code=500, content={"detail": "Add API_KEY in Render Environment"})
    body = await request.json()
    msgs = [{"role": "system", "content": PROMPTS.get(body.get("niche", "det"), PROMPTS["det"])}]
    for m in body.get("history", [])[-6:]:
        if m.get("role") in ("user", "assistant"):
            msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": body.get("message", "")})

    req = urllib.request.Request(
        API_URL,
        data=json.dumps({"model": "gpt-4o-mini", "messages": msgs, "temperature": 0.4, "max_tokens": 220}).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            text = json.loads(r.read().decode())["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        return JSONResponse(status_code=502, content={"detail": f"GPTunneL error {e.code}"})
    except Exception as e:
        return JSONResponse(status_code=502, content={"detail": str(e)})

    crm = None
    if "[CRM_DATA]" in text and "[/CRM_DATA]" in text:
        try:
            s = text.index("[CRM_DATA]") + 10
            e = text.index("[/CRM_DATA]")
            crm = json.loads(text[s:e].strip())
            text = text[:text.index("[CRM_DATA]")].strip()
        except Exception:
            text = text.split("[CRM_DATA]")[0].strip()

    return {"reply": text, "crm_booking": crm}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 10000)))
  
