import time
from pathlib import Path

import streamlit as st

from agent import generate_test_with_ai, heal_test_with_ai
from parser import full_analysis
from prompts import SYSTEM_PROMPT, build_user_prompt
from utils import read_prototype_files, save_generated_test, save_uploaded_file
from validator import run_pytest_with_coverage

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AI Automation",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# Custom CSS — dark terminal aesthetic
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Page background */
.stApp {
    background: #0d0f14;
    color: #e2e8f0;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #111318 !important;
    border-right: 1px solid #1e2130;
}
section[data-testid="stSidebar"] * {
    color: #94a3b8 !important;
}
section[data-testid="stSidebar"] label {
    font-size: 0.75rem !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #64748b !important;
}

/* Header */
.forge-header {
    display: flex;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 2px;
}
.forge-title {
    font-family: 'DM Mono', monospace;
    font-size: 1.6rem;
    font-weight: 500;
    color: #f1f5f9;
    letter-spacing: -0.02em;
}
.forge-badge {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    background: #22c55e22;
    color: #22c55e;
    border: 1px solid #22c55e44;
    padding: 2px 8px;
    border-radius: 4px;
    letter-spacing: 0.1em;
}
.forge-sub {
    font-size: 0.82rem;
    color: #475569;
    font-family: 'DM Mono', monospace;
    margin-bottom: 24px;
}

/* Section labels */
.section-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    color: #475569;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 6px;
    border-bottom: 1px solid #1e2130;
    padding-bottom: 6px;
}

/* Analysis cards */
.analysis-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 16px;
}
.analysis-card {
    background: #111318;
    border: 1px solid #1e2130;
    border-radius: 6px;
    padding: 10px 14px;
}
.analysis-card .label {
    font-size: 0.68rem;
    color: #475569;
    font-family: 'DM Mono', monospace;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 4px;
}
.analysis-card .value {
    font-family: 'DM Mono', monospace;
    font-size: 1.1rem;
    font-weight: 500;
    color: #e2e8f0;
}

/* Dep pills */
.dep-container { display: flex; flex-wrap: wrap; gap: 5px; margin: 6px 0; }
.dep-pill {
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    padding: 2px 8px;
    border-radius: 4px;
    border: 1px solid;
}
.dep-external { background: #7c3aed18; color: #a78bfa; border-color: #7c3aed44; }
.dep-stdlib   { background: #0ea5e918; color: #38bdf8; border-color: #0ea5e944; }
.dep-local    { background: #10b98118; color: #34d399; border-color: #10b98144; }

/* Callable table */
.callable-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    margin-bottom: 12px;
}
.callable-table th {
    text-align: left;
    color: #475569;
    padding: 6px 8px;
    border-bottom: 1px solid #1e2130;
    font-weight: 400;
    letter-spacing: 0.06em;
}
.callable-table td {
    padding: 6px 8px;
    border-bottom: 1px solid #111318;
    color: #94a3b8;
    vertical-align: top;
}
.callable-table td.fn-name { color: #93c5fd; }
.callable-table td.fn-kind { color: #475569; }

/* Status banner */
.status-banner {
    border-radius: 6px;
    padding: 10px 16px;
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    margin: 12px 0;
    border-left: 3px solid;
    display: flex;
    align-items: center;
    gap: 10px;
}
.status-pass { background: #22c55e10; border-color: #22c55e; color: #86efac; }
.status-fail { background: #ef444410; border-color: #ef4444; color: #fca5a5; }
.status-heal { background: #f59e0b10; border-color: #f59e0b; color: #fcd34d; }

/* Metric row */
.metric-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 12px 0;
}
.metric-box {
    background: #111318;
    border: 1px solid #1e2130;
    border-radius: 6px;
    padding: 12px 16px;
    text-align: center;
}
.metric-box .m-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 6px;
}
.metric-box .m-value {
    font-family: 'DM Mono', monospace;
    font-size: 1.4rem;
    font-weight: 500;
    color: #e2e8f0;
}
.metric-box .m-value.green { color: #22c55e; }
.metric-box .m-value.red   { color: #ef4444; }
.metric-box .m-value.amber { color: #f59e0b; }

/* Coverage bar */
.cov-bar-bg {
    height: 6px;
    background: #1e2130;
    border-radius: 3px;
    margin-top: 6px;
    overflow: hidden;
}
.cov-bar-fill {
    height: 100%;
    border-radius: 3px;
    transition: width 0.6s ease;
}

/* Test result table */
.test-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
}
.test-table th {
    text-align: left;
    color: #475569;
    padding: 6px 10px;
    border-bottom: 1px solid #1e2130;
    font-weight: 400;
    letter-spacing: 0.06em;
}
.test-table td {
    padding: 6px 10px;
    border-bottom: 1px solid #0d0f14;
    color: #94a3b8;
}
.test-table tr:last-child td { border-bottom: none; }
.badge-pass { color: #22c55e; }
.badge-fail { color: #ef4444; }
.badge-skip { color: #f59e0b; }
.test-name  { color: #93c5fd; max-width: 360px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Code area override */
.stCodeBlock {
    background: #090b10 !important;
    border: 1px solid #1e2130 !important;
    border-radius: 6px !important;
}

/* Divider */
hr { border-color: #1e2130 !important; margin: 20px 0 !important; }

/* Button */
.stButton > button {
    background: #22c55e !important;
    color: #0d0f14 !important;
    border: none !important;
    border-radius: 5px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.8rem !important;
    letter-spacing: 0.05em !important;
    padding: 10px 24px !important;
    font-weight: 500 !important;
    transition: opacity 0.15s;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* Expander */
.streamlit-expanderHeader {
    font-family: 'DM Mono', monospace !important;
    font-size: 0.75rem !important;
    color: #475569 !important;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Folders
# ─────────────────────────────────────────────
prototype_dir = Path("prototypes")
generated_dir = Path("generated_tests")
prototype_dir.mkdir(exist_ok=True)
generated_dir.mkdir(exist_ok=True)

# ─────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────
st.markdown("""
<div class="forge-header">
  <span class="forge-title">🤖 AI Automation</span>
  <span class="forge-badge">AI · BETA</span>
</div>
<div class="forge-sub">// generate → validate → self-heal → ship</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Configuration")

    # ── API Key ───────────────────────────────
    st.markdown("**OpenAI API key**")
    api_key_input = st.text_input(
        "API key",
        type="password",
        value=st.session_state.get("api_key", ""),
        placeholder="sk-...",
        label_visibility="collapsed",
    )
    if api_key_input:
        st.session_state["api_key"] = api_key_input
        st.markdown(
            '<div style="font-family:monospace;font-size:0.68rem;'            'color:#22c55e;margin-top:-8px;margin-bottom:4px;">● key saved for this session</div>',
            unsafe_allow_html=True,
        )
    else:
        import os as _os
        env_key = _os.getenv("OPENAI_API_KEY", "")
        if env_key:
            st.session_state["api_key"] = env_key
            st.markdown(
                '<div style="font-family:monospace;font-size:0.68rem;'                'color:#38bdf8;margin-top:-8px;margin-bottom:4px;">● using OPENAI_API_KEY env var</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="font-family:monospace;font-size:0.68rem;'                'color:#ef4444;margin-top:-8px;margin-bottom:4px;">○ no key — enter one above</div>',
                unsafe_allow_html=True,
            )

    st.markdown("---")

    uploaded_file = st.file_uploader("Upload a Python file", type=["py"])

    files = read_prototype_files(prototype_dir)
    selected_file = st.selectbox(
        "Or pick from prototypes/",
        ["— select —"] + files,
    )

    st.markdown("---")
    st.markdown("**Test focus**")
    edge_cases  = st.checkbox("Edge case scanning", value=True)
    performance = st.checkbox("Performance checks", value=False)
    security    = st.checkbox("Security focus", value=False)

    st.markdown("---")
    st.markdown("**Self-healing**")
    max_retries = st.slider("Max retry attempts", 0, 5, 3)

    st.markdown("---")
    use_mock_ai = st.checkbox("Mock AI (UI testing only)", value=False)

# Resolve active API key once, outside sidebar
active_api_key = st.session_state.get("api_key") or None

# ─────────────────────────────────────────────
# Load source
# ─────────────────────────────────────────────
source_code = ""
file_name   = ""
module_name = ""

if uploaded_file is not None:
    file_name, source_code = save_uploaded_file(uploaded_file, prototype_dir)
    module_name = Path(file_name).stem
elif selected_file != "— select —":
    fp = prototype_dir / selected_file
    file_name   = selected_file
    source_code = fp.read_text(encoding="utf-8")
    module_name = fp.stem

# ─────────────────────────────────────────────
# Main content
# ─────────────────────────────────────────────
if not source_code:
    st.markdown("""
    <div style="text-align:center; padding: 80px 0; color: #334155;">
        <div style="font-family: 'DM Mono', monospace; font-size: 2rem; margin-bottom: 12px;">∅</div>
        <div style="font-family: 'DM Mono', monospace; font-size: 0.85rem;">
            Upload a .py file or select one from the sidebar to begin.
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ─── Analysis ─────────────────────────────────
analysis = full_analysis(source_code)
classified = analysis["classified_deps"]
callables  = analysis["callables"]
complexity = analysis["complexity"]

st.markdown(f"<div class='section-label'>/ source analysis — {file_name}</div>", unsafe_allow_html=True)

# Stat cards
loc_val  = complexity["loc"]
fn_count = len([c for c in callables if c["kind"] in ("function", "async_function")])
cl_count = len([c for c in callables if c["kind"] == "class"])
cplx     = complexity["complexity"]
cplx_color = {"low": "#22c55e", "medium": "#f59e0b", "high": "#ef4444"}.get(cplx, "#94a3b8")

st.markdown(f"""
<div class="analysis-grid">
  <div class="analysis-card">
    <div class="label">Lines of code</div>
    <div class="value">{loc_val}</div>
  </div>
  <div class="analysis-card">
    <div class="label">Functions / Classes</div>
    <div class="value">{fn_count} / {cl_count}</div>
  </div>
  <div class="analysis-card">
    <div class="label">Complexity</div>
    <div class="value" style="color:{cplx_color}">{cplx.upper()}</div>
  </div>
</div>
""", unsafe_allow_html=True)

# Dependency pills
if analysis["dependencies"]:
    pills_html = '<div class="dep-container">'
    for d in classified["external"]:
        pills_html += f'<span class="dep-pill dep-external">{d}</span>'
    for d in classified["stdlib"]:
        pills_html += f'<span class="dep-pill dep-stdlib">{d}</span>'
    for d in classified["local"]:
        pills_html += f'<span class="dep-pill dep-local">{d}</span>'
    pills_html += "</div>"
    st.markdown(
        '<div style="font-family:\'DM Mono\',monospace;font-size:0.68rem;color:#475569;letter-spacing:0.08em;'
        'text-transform:uppercase;margin-bottom:4px;">Dependencies</div>' + pills_html,
        unsafe_allow_html=True,
    )

# ─── Two-column view ──────────────────────────
col1, col2 = st.columns(2, gap="medium")

with col1:
    st.markdown("<div class='section-label'>/ prototype</div>", unsafe_allow_html=True)
    st.code(source_code, language="python", line_numbers=True)

    if callables:
        rows = ""
        for c in callables:
            kind_label = {
                "function": "fn",
                "async_function": "async fn",
                "class": "class",
            }.get(c["kind"], c["kind"])
            sig = f"({', '.join(c['args'])}){c['returns']}" if c["args"] or c["returns"] else ""
            rows += f"""
            <tr>
              <td class="fn-kind">{kind_label}</td>
              <td class="fn-name">{c['name']}</td>
              <td>{sig[:60] or '—'}</td>
            </tr>"""

        st.markdown(f"""
        <div class='section-label' style='margin-top:12px;'>/ detected callables</div>
        <table class="callable-table">
          <thead><tr><th>kind</th><th>name</th><th>signature</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
        """, unsafe_allow_html=True)

with col2:
    st.markdown("<div class='section-label'>/ generated tests</div>", unsafe_allow_html=True)
    code_placeholder = st.empty()
    code_placeholder.markdown("""
    <div style="background:#090b10;border:1px solid #1e2130;border-radius:6px;
         padding:40px 24px;text-align:center;font-family:'DM Mono',monospace;
         font-size:0.78rem;color:#334155;min-height:200px;display:flex;
         align-items:center;justify-content:center;">
      awaiting generation…
    </div>
    """, unsafe_allow_html=True)

st.markdown("<hr>", unsafe_allow_html=True)

# ─── Generate button ──────────────────────────
if st.button("⚗  Generate Test Suite", type="primary"):
    start_time = time.time()

    prompt = SYSTEM_PROMPT + "\n" + build_user_prompt(
        source_code=source_code,
        module_name=module_name,
        dependencies=analysis["dependencies"],
        callables=callables,
        classified_deps=classified,
        needs_mocking=analysis["needs_mocking"],
        edge_cases=edge_cases,
        performance=performance,
        security=security,
    )

    # ─── Streaming generation ─────────────────
    with col2:
        st.markdown("<div class='section-label'>/ generated tests</div>", unsafe_allow_html=True)
        stream_container = st.empty()
        accumulated_code = []

        if use_mock_ai:
            from agent import _mock_test_response
            generated_code = _mock_test_response(module_name)
            code_placeholder.code(generated_code, language="python", line_numbers=True)
        else:
            status_msg = st.empty()
            status_msg.markdown(
                "<div class='status-banner status-heal'>⟳ &nbsp;streaming from Claude…</div>",
                unsafe_allow_html=True,
            )

            def on_chunk(chunk):
                accumulated_code.append(chunk)
                preview = "".join(accumulated_code)
                stream_container.code(preview, language="python")

            try:
                if not active_api_key:
                    st.error("No API key found. Enter your OpenAI API key in the sidebar.")
                    st.stop()
                generated_code = generate_test_with_ai(
                    prompt=prompt,
                    source_code=source_code,
                    module_name=module_name,
                    use_mock=False,
                    stream_callback=on_chunk,
                    api_key=active_api_key,
                )
                stream_container.empty()
                code_placeholder.code(generated_code, language="python", line_numbers=True)
                status_msg.empty()
            except Exception as e:
                err = str(e)
                if any(x in err for x in ("rate limit", "unavailable", "429", "529", "overloaded")):
                    st.error(
                        "⚠️ The OpenAI API is currently rate limited or overloaded. "
                        "This is temporary — wait 15–30 seconds and click Generate again."
                    )
                else:
                    st.error(f"Generation failed: {e}")
                st.stop()

    # ─── Save + run pytest ────────────────────
    test_file = save_generated_test(module_name, generated_code, generated_dir)

    st.markdown("<div class='section-label'>/ validation</div>", unsafe_allow_html=True)

    with st.spinner("Running pytest…"):
        result = run_pytest_with_coverage(test_file, module_name, extra_pythonpath=prototype_dir)

    retry_count  = 0
    healing_done = False

    while not result["success"] and retry_count < max_retries:
        retry_count += 1
        st.markdown(
            f"<div class='status-banner status-heal'>⟳ &nbsp;self-healing — attempt {retry_count} / {max_retries}</div>",
            unsafe_allow_html=True,
        )

        traceback_text = (result["stdout"] or "") + "\n" + (result["stderr"] or "")

        fixed_code = heal_test_with_ai(
            source_code=source_code,
            failed_test_code=generated_code,
            traceback=traceback_text,
            module_name=module_name,
            attempt=retry_count,
            use_mock=use_mock_ai,
            api_key=active_api_key,
        )

        generated_code = fixed_code
        code_placeholder.code(generated_code, language="python", line_numbers=True)
        test_file = save_generated_test(module_name, generated_code, generated_dir)

        with st.spinner(f"Re-running pytest (attempt {retry_count})…"):
            result = run_pytest_with_coverage(test_file, module_name, extra_pythonpath=prototype_dir)

        if result["success"]:
            healing_done = True

    elapsed = round(time.time() - start_time, 2)
    cov_val = result.get("coverage")

    # ─── Status banner ────────────────────────
    if result["success"]:
        banner_class = "status-pass"
        if retry_count == 0:
            banner_text = "✓ &nbsp;all tests passed on first generation"
        else:
            banner_text = f"✓ &nbsp;tests passed after {retry_count} self-healing attempt(s)"
    else:
        banner_class = "status-fail"
        banner_text  = f"✗ &nbsp;tests still failing after {retry_count} attempt(s)"

    st.markdown(
        f"<div class='status-banner {banner_class}'>{banner_text}</div>",
        unsafe_allow_html=True,
    )

    # ─── Metric row ───────────────────────────
    cov_display = f"{cov_val}%" if cov_val is not None else "—"
    cov_color   = "green" if (cov_val or 0) >= 85 else "amber" if (cov_val or 0) >= 60 else "red"
    status_display = "PASS" if result["success"] else "FAIL"
    status_color   = "green" if result["success"] else "red"

    passed_c = result.get("passed_count", 0)
    failed_c = result.get("failed_count", 0)
    total_c  = result.get("total_count", 0)

    st.markdown(f"""
    <div class="metric-row">
      <div class="metric-box">
        <div class="m-label">Status</div>
        <div class="m-value {status_color}">{status_display}</div>
      </div>
      <div class="metric-box">
        <div class="m-label">Coverage</div>
        <div class="m-value {cov_color}">{cov_display}</div>
        <div class="cov-bar-bg">
          <div class="cov-bar-fill" style="width:{cov_val or 0}%;
               background:{'#22c55e' if (cov_val or 0) >= 85 else '#f59e0b' if (cov_val or 0) >= 60 else '#ef4444'}"></div>
        </div>
      </div>
      <div class="metric-box">
        <div class="m-label">Tests</div>
        <div class="m-value">{passed_c}<span style="color:#475569;font-size:0.9rem"> / {total_c}</span></div>
      </div>
      <div class="metric-box">
        <div class="m-label">Runtime</div>
        <div class="m-value amber">{elapsed}s</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ─── Per-test result table ─────────────────
    test_results = result.get("test_results", [])
    if test_results:
        st.markdown("<div class='section-label' style='margin-top:16px;'>/ test results</div>", unsafe_allow_html=True)

        rows_html = ""
        for t in test_results:
            s = t["status"]
            badge_class = "badge-pass" if s == "passed" else "badge-skip" if s in ("skipped", "xfail") else "badge-fail"
            symbol      = "✓" if s == "passed" else "○" if s in ("skipped", "xfail") else "✗"
            short_name  = t["name"].split("::")[-1] if "::" in t["name"] else t["name"]
            detail      = t.get("detail", "")[:80]
            rows_html += f"""
            <tr>
              <td class="{badge_class}">{symbol}</td>
              <td class="test-name" title="{t['name']}">{short_name}</td>
              <td style="color:#475569">{detail}</td>
            </tr>"""

        st.markdown(f"""
        <div style="background:#090b10;border:1px solid #1e2130;border-radius:6px;padding:8px 0;">
          <table class="test-table">
            <thead><tr><th></th><th>test</th><th>detail</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)

    # ─── Raw output expanders ──────────────────
    with st.expander("pytest stdout", expanded=False):
        st.code(result["stdout"] or "(empty)", language="text")

    with st.expander("stderr / coverage details", expanded=False):
        st.code(result["stderr"] or "(empty)", language="text")

    with st.expander("executed command", expanded=False):
        st.code(result.get("command", ""), language="bash")
