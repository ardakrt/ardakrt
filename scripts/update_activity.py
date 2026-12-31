"""Generate a self-contained profile graph from GitHub's contribution calendar."""

import json
import math
import subprocess
from datetime import date

from pathlib import Path


QUERY = '''query {
  user(login: "ardakrt") {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}'''


def main():
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    )
    payload = json.loads(result.stdout)
    if payload.get("errors"):
        raise RuntimeError("GitHub did not return the contribution calendar")
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]][-31:]

    if len(days)!=31:
        raise RuntimeError("Incomplete calendar")
    render(days,Path(__file__).resolve().parents[1]/"assets")


def render(days,folder):
    folder.mkdir(exist_ok=True)
    for width, name in [(840,"activity.svg"),(370,"activity-mobile.svg")]:
        (folder/name).write_text(chart(days,width),encoding="utf8")


def chart(days,width):
    mobile=width<600
    values=[int(d["contributionCount"]) for d in days]
    dates=[date.fromisoformat(d["date"]) for d in days]
    height=154 if mobile else 143
    x0=35
    bottom=height-26
    top=43
    step=(width-x0)/len(days)
    maximum=max(4,math.ceil(max(values)/4)*4)
    ticks=[0,maximum//2,maximum]
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
        f'<title>{sum(values)} contributions from {dates[0]} to {dates[-1]}</title>',
        '<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;fill:#57606a}.head{fill:#1f2328;font-weight:600}line{stroke:#d8dee4}rect{fill:#2da44e}.high{fill:#116329}.zero{fill:#d8dee4}@media(prefers-color-scheme:dark){text{fill:#9198a1}.head{fill:#f0f6fc}line{stroke:#29323d}rect{fill:#269849}.high{fill:#56d364}.zero{fill:#30363d}}</style>']
    def txt(x,y,s,size=13,anchor="start",cls=""):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" class="{cls}">{s}</text>')
    txt(0,20,f"{sum(values)} contributions in 31 days",16,"start","head")
    txt(width-1,20,f"{sum(v>0 for v in values)} active days",14,"end")
    for v in ticks:
        y=bottom-(bottom-top)*v/maximum
        txt(x0-7,y+4,v,12,"end")
        svg.append(f'<line x1="{x0}" y1="{y}" x2="{width}" y2="{y}" stroke-dasharray="3 4"/>')
    for i,v in enumerate(values):
        h=max(2,(bottom-top)*v/maximum)
        x=x0+step*(i+0.5)
        cls="zero" if not v else "high" if v==max(values) else "bar"
        svg.append(f'<rect x="{x-step*.355:.2f}" y="{bottom-h:.2f}" width="{step*.71:.2f}" height="{h:.2f}" rx="{min(h/2,2.5)}" class="{cls}"><title>{dates[i]}: {v} contributions</title></rect>')
        if i%(10 if mobile else 5)==0:
            txt(0 if i==0 else width-1 if i==30 else x,height-4,dates[i].strftime("%b %d"),13,"start" if i==0 else "end" if i==30 else "middle")
    return "\n".join(svg+["</svg>"])


if __name__=="__main__":
    main()
