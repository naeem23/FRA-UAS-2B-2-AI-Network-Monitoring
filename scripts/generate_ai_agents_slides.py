from pathlib import Path

SLIDES = [
    ("AI Agents for Autonomous Network Monitoring", [
        "FRA-UAS Mobile Computing Seminar (WiSe 2026/27)",
        "Group 2: Open5GS + UERANSIM AI Network Monitoring",
        "Architecture, Tool Calling, 5G Monitoring & Guardrails",
    ]),
    ("1. What Are AI Agents?", [
        "- LLM-powered systems that observe, plan, call tools, and iterate",
        "- Go beyond single-turn chat by interacting with external tools",
        "- Follow structured loops: Observe -> Reason -> Act -> Verify",
    ]),
    ("2. Core Agent Components", [
        "- Perception: Consumes alerts, logs, metrics, and operator input",
        "- Reasoning & Planning: Breaks goals into steps (e.g., ReAct)",
        "- Tool Calling: Executes structured functions/APIs reliably",
        "- Memory: Tracks active incident context and runbook notes",
    ]),
    ("3. 5G Core Monitoring Use Case", [
        "- Webhook alerts on anomalies (e.g., UPF high CPU or restarts)",
        "- Agent inspects container logs, stats, and lifecycle events",
        "- Summarizes correlated signals for faster triage",
    ]),
    ("4. Safety, Cost & Guardrails", [
        "- Human-in-the-loop approval before disruptive actions",
        "- Bounded steps and budgets prevent loops and surprise costs",
        "- Secrets stay in local .env and are excluded from Git",
    ]),
    ("5. Summary & References", [
        "- Grounded tool use reduces guesswork during troubleshooting",
        "- Handout: docs/ai_agents_handout.md",
        "- Bibliography: docs/ai_agents_bibliography.md",
    ]),
]

def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

def write_slides_pdf(slides, out_path: Path) -> None:
    objs = []
    def add(b):
        objs.append(b.encode("latin-1") if isinstance(b, str) else b)
        return len(objs)

    f1 = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    f2 = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    pages_idx = add("")
    page_ids = []

    for i, (title, bullets) in enumerate(slides, 1):
        ops = [
            "BT", f"/F2 24 Tf 50 535 Td ({esc(title)}) Tj", "ET",
            "0.2 0.45 0.75 RG 2 w 50 515 m 742 515 l S",
        ]
        y = 460
        for line in bullets:
            ops += ["BT", f"/F1 15 Tf 60 {y} Td ({esc(line)}) Tj", "ET"]
            y -= 42
        ops += ["BT", f"/F1 11 Tf 685 28 Td (Slide {i}/{len(slides)}) Tj", "ET"]
        stream = "\n".join(ops).encode("latin-1")
        cid = add(f"<< /Length {len(stream)} >>\nstream\n".encode("latin-1") + stream + b"\nendstream")
        pid = add(
            f"<< /Type /Page /Parent {pages_idx} 0 R /MediaBox [0 0 792 612] "
            f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {cid} 0 R >>"
        )
        page_ids.append(pid)

    kids = " ".join(f"{p} 0 R" for p in page_ids)
    objs[pages_idx - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")
    root = add(f"<< /Type /Catalog /Pages {pages_idx} 0 R >>")

    buf = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for idx, o in enumerate(objs, 1):
        offs.append(len(buf))
        buf += f"{idx} 0 obj\n".encode("latin-1") + o + b"\nendobj\n"

    xref = len(buf)
    buf += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode("latin-1")
    for off in offs[1:]:
        buf += f"{off:010d} 00000 n \n".encode("latin-1")
    buf += f"trailer\n<< /Size {len(objs)+1} /Root {root} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1")
    out_path.write_bytes(bytes(buf))

if __name__ == "__main__":
    dest = Path("docs/ai_agents_seminar_slides.pdf")
    write_slides_pdf(SLIDES, dest)
    print("PDF_OK", dest.stat().st_size)
