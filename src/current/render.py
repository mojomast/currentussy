from __future__ import annotations
import json
from .models import to_jsonable


def render_json(data: dict) -> str:
    return json.dumps(to_jsonable(data), indent=2, sort_keys=True)


def bar(value: float, width: int = 18, fill: str = "█") -> str:
    n=max(0,min(width,round(value*width)))
    return fill*n + "░"*(width-n)


def render_report(data: dict) -> str:
    lines=[]
    wm=data["water_mass"]; halo=data["halocline"]; thermo=data["thermocline"]; drift=data["ekman_drift"]
    lines.append("# Current Travel Flow Forecast")
    lines.append("")
    lines.append(f"Water mass: {wm['type']} ({wm['social']})")
    lines.append(f"Psychological density: {wm['psychological_density']}")
    lines.append("")
    lines.append("## Boundary crossings")
    lines.append(f"Halocline: {halo['label']} strength {halo['strength']} — expect ~{halo['adaptation_days']} adaptation day(s); largest gradient: {halo['largest_gradient']}.")
    lines.append(f"Thermocline: {thermo['label']} disruption {thermo['disruption']} — sleep/climate equilibration ~{thermo['equilibration_nights']} night(s).")
    lines.append(f"Ekman drift: {drift['label']} at {drift['drift_degrees']}° off-course; rest deficit {drift['rest_deficit_days']} day(s).")
    lines.append("")
    lines.append("## Daily current map")
    for d in data["forecast"]:
        lines.append(f"Day {d['day']:>2}: energy {bar(float(d['energy']))} {d['energy']:.2f} | up {d['upwelling']:.2f} | down {d['downwelling']:.2f} — {d['state']}")
    lines.append("")
    lines.append(f"Upwelling window: days {', '.join(map(str,data['upwelling_days']))}")
    if data["downwelling_days"]:
        lines.append(f"Downwelling risk: days {', '.join(map(str,data['downwelling_days']))}")
    else:
        lines.append("Downwelling risk: none forecast above threshold")
    res=data["residence_time"]
    lines.append(f"Residence time: {res['label']} — half-life {res['half_life_days']} days, mix-out ~{res['mixout_days']} days.")
    lines.append("")
    if data.get("gyres"):
        lines.append("## Gyre warnings")
        for g in data["gyres"]:
            lines.append(f"- {g['warning']} (n={g['count']}, avg energy={g['avg_energy']})")
        lines.append("")
    lines.append("## Recommendations")
    for r in data["recommendations"]:
        lines.append(f"- {r}")
    return "\n".join(lines)
