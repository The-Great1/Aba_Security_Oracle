import sys
import os
import pathlib
import json

# Ensure project root is on sys.path so "brain" imports reliably
project_root = str(pathlib.Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from brain.gpt_oss_brain import run_gpt_oss_brain
import folium
from folium.plugins import HeatMap

import streamlit as st

st.title("Aba Security Oracle")
query = st.text_input("Enter query:", "Security gaps in Aba")

if st.button("Analyze"):
    with st.spinner("Thinking..."):
        result = run_gpt_oss_brain(query)
    st.success("Analysis Complete!")

    # Parse the result (Gemini text + clean JSON at the end)
    try:
        # Search for the actual JSON object start: "gaps": [
        json_start = result.find('"gaps":')
        if json_start == -1:
            raise ValueError("No 'gaps' key found in response")
        
        # Work backward to find the opening { before "gaps"
        json_start = result.rfind('{', 0, json_start)
        if json_start == -1:
            raise ValueError("No opening brace found")
        
        json_end = result.rfind('}')
        if json_end == -1 or json_end <= json_start:
            raise ValueError("No closing brace found")
        
        # Extract JSON
        json_str = result[json_start:json_end+1]
        analysis = json.loads(json_str)
        text_response = result[:json_start].strip()
    except json.JSONDecodeError as e:
        st.error(f"JSON decode error at char {e.pos}: {e.msg}")
        text_response = result
        analysis = {}
    except Exception as e:
        st.error(f"Parse error: {e}")
        text_response = result
        analysis = {}

    # Debug: show what we parsed
    #st.write("Analysis keys:", list(analysis.keys()))
    #st.write(f"Heat points: {len(analysis.get('gaps', []))}, Routes: {len(analysis.get('routes', []))}")
    
    # Display the nice text from Gemini
    st.write(text_response)

    # Always create folders (in case they were deleted)
    os.makedirs("maps", exist_ok=True)
    os.makedirs("reports", exist_ok=True)

    # Build the map (even if analysis is empty, show a nice map)
    m = folium.Map(location=[5.107, 7.369], zoom_start=12, tiles="OpenStreetMap")

    # Heatmap from gaps (red areas = high threat)
    heat_data = [[gap['lat'], gap['lon']] for gap in analysis.get('gaps', [])]
    if heat_data:
        HeatMap(heat_data, radius=15).add_to(m)

    # Orange markers for security gaps
    for gap in analysis.get('gaps', []):
        folium.CircleMarker(
            location=[gap['lat'], gap['lon']],
            radius=8,
            color='orange',
            fill=True,
            fillOpacity=0.8,
            popup=gap['type']
        ).add_to(m)

    # Blue lines for escape routes
    for route in analysis.get('routes', []):
        if route:  # Only if route has points
            folium.PolyLine(route, color='blue', weight=4, opacity=0.8, popup="Escape Route").add_to(m)

    # Red markers for crime clusters
    summary = analysis.get('summary', {})
    for cluster_id in summary.get('lat', {}):
        lat = summary['lat'][cluster_id]
        lon = summary['lon'][cluster_id]
        crime = summary['dominant_crime'][cluster_id]
        folium.Marker(
            location=[lat, lon],
            popup=f"Cluster {cluster_id}: {crime}",
            icon=folium.Icon(color='red', icon='info-sign')
        ).add_to(m)

    # Add legend
    legend_html = '''
    <div style="position: fixed; 
                bottom: 30px; right: 30px; width: 15%; max-width: 260px; height: auto; 
                background-color: rgba(255,255,255,0.95); border:1px solid grey; z-index:9999; 
                font-size:10px; padding: 8px; border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.2);">
        <p style="margin: 0 0 6px 0; font-weight: bold; font-size: 11px;">Aba Security Oracle</p>
        
        <div style="margin: 5px 0;">
            <i style="background: linear-gradient(to right, blue, cyan); width: 12px; height: 12px; display: inline-block; margin-right: 5px; border-radius: 2px;"></i>
            <span>Heatmap (Density)</span>
        </div>
        
        <div style="margin: 5px 0;">
            <i style="background: orange; width: 12px; height: 12px; display: inline-block; margin-right: 5px; border-radius: 50%;"></i>
            <span>Security Gaps</span>
        </div>
        
        <div style="margin: 5px 0;">
            <i style="background: blue; width: 20px; height: 3px; display: inline-block; margin-right: 5px; vertical-align: middle;"></i>
            <span>Escape Routes</span>
        </div>
        
        <div style="margin: 5px 0;">
            <i style="background: red; width: 12px; height: 12px; display: inline-block; margin-right: 5px; border-radius: 50%; border: 1px solid darkred;"></i>
            <span>Hotspots</span>
        </div>
        
        <hr style="margin: 8px 0; border: none; border-top: 1px solid #ccc;">
        <p style="margin: 2px 0; font-size: 10px; color: #666;">
            <b>Gaps:</b> {gaps_count} | <b>Routes:</b> {routes_count}
        </p>
    </div>
    '''
    
    legend_html = legend_html.format(
        gaps_count=len(analysis.get('gaps', [])),
        routes_count=len(analysis.get('routes', []))
    )
    
    m.get_root().html.add_child(folium.Element(legend_html))

    # Show the map in Streamlit — render full HTML so plugins load
    html_str = m.get_root().render()
    st.components.v1.html(html_str, height=600)

    # Save the map (populates maps folder)
    m.save('maps/report.html')
    st.success("Map saved to maps/report.html (open it in browser for full zoom)")

    # Save PDF report (populates reports folder)
    try:
        from fpdf import FPDF

        def is_valid_ttf(path):
            try:
                with open(path, "rb") as f:
                    head = f.read(4)
                return head in (b"\x00\x01\x00\x00", b"OTTO")
            except Exception:
                return False

        pdf = FPDF()
        # try multiple font candidates
        font_candidates = [os.path.join("fonts", "DejaVuSans.ttf"),
                           os.path.join("fonts", "NotoSans-Regular.ttf")]
        chosen_font = next((p for p in font_candidates if os.path.exists(p) and is_valid_ttf(p)), None)

        if chosen_font:
            pdf.add_page()
            # register regular AND bold variants (use same file if bold TTF not present)
            pdf.add_font("UIFONT", "", chosen_font, uni=True)
            pdf.add_font("UIFONT", "B", chosen_font, uni=True)  # ensure "UIFONT" bold exists
            pdf.set_font("UIFONT", size=11)
            use_unicode = True
        else:
            # Fallback: sanitize and use core font
            pdf.add_page()
            pdf.set_font("Arial", size=11)
            # sanitize common problematic characters
            if text_response:
                text_response = (text_response
                                .replace("–", "-")
                                .replace("—", "-")
                                .replace("…", "..."))
                # remove non-latin by normalizing
                import unicodedata
                text_response = unicodedata.normalize("NFKD", text_response).encode("latin-1", errors="replace").decode("latin-1")
            use_unicode = False

        # Title
        if use_unicode:
            pdf.set_font("UIFONT", style="B", size=16)
        else:
            pdf.set_font("Arial", style="B", size=16)
        pdf.cell(0, 10, "Aba Security Oracle - Analysis Report", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

        # Content
        if use_unicode:
            pdf.set_font("UIFONT", size=11)
        else:
            pdf.set_font("Arial", size=11)
        
        if text_response:
            pdf.multi_cell(0, 5, text_response)

        # Summary stats
        pdf.ln(5)
        if use_unicode:
            pdf.set_font("UIFONT", style="B", size=12)
        else:
            pdf.set_font("Arial", style="B", size=12)
        pdf.cell(0, 10, "Summary Statistics", new_x="LMARGIN", new_y="NEXT")
        if use_unicode:
            pdf.set_font("UIFONT", size=11)
        else:
            pdf.set_font("Arial", size=11)
        pdf.cell(0, 10, f"Security Gaps: {len(analysis.get('gaps', []))}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 10, f"Crime Routes: {len(analysis.get('routes', []))}", new_x="LMARGIN", new_y="NEXT")

        pdf.output("reports/latest.pdf")
        st.success("PDF report saved to reports/latest.pdf")
    except Exception as e:
        st.warning(f"PDF save failed: {e}")