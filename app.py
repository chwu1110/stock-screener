import os
import finlab
from finlab import data
import pandas as pd
from datetime import datetime, timedelta, date
import requests
from flask import Flask, render_template_string
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)

FINLAB_API_KEY = "LBmwu3n0/lor77y1Z0aBH/Q0WBI6+bLJrA2TlchZAM1jb6jJaURRbaQRZRWjozwP#vip_m"

def is_valid_stock(sid):
    if not sid:
        return False
    sid = sid.strip().upper().replace(".TWO", "").replace(".TW", "")
    if len(sid) == 4 and sid.isdigit():
        return True
    return False


def clean_stock_id(sid):
    """清洗股票代號：去除 .TW / .TWO 後綴，轉大寫"""
    if not sid:
        return ""
    return sid.strip().upper().replace(".TWO", "").replace(".TW", "")




HOME_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>台股選股平台</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Microsoft JhengHei', sans-serif; background: #0f172a; color: #e2e8f0; padding: 40px 30px; }
        h1 { text-align: center; font-size: 28px; margin-bottom: 8px; color: #f8fafc; }
        .subtitle { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 40px; }
        .grid { display: flex; flex-wrap: wrap; gap: 20px; justify-content: center; }
        .card { background: #1e293b; border-radius: 16px; padding: 28px 24px; width: 260px; cursor: pointer; text-decoration: none; color: inherit; transition: transform 0.2s, box-shadow 0.2s; border: 1px solid #334155; }
        .card:hover { transform: translateY(-4px); box-shadow: 0 8px 30px rgba(0,0,0,0.4); border-color: #4f6e9f; }
        .card-icon { font-size: 36px; margin-bottom: 14px; }
        .card-title { font-size: 16px; font-weight: bold; margin-bottom: 8px; color: #f1f5f9; }
        .card-desc { font-size: 13px; color: #94a3b8; margin-bottom: 16px; line-height: 1.5; }
        .card-count { font-size: 28px; font-weight: bold; color: #38bdf8; }
        .card-count-label { font-size: 12px; color: #64748b; margin-top: 2px; }
        .updated { text-align: center; color: #475569; font-size: 12px; margin-top: 40px; }
        .section-title { width: 100%; text-align: center; font-size: 18px; font-weight: bold; color: #94a3b8; margin: 30px 0 10px 0; letter-spacing: 2px; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        .card-emerging { border-color: #1e4a6e; }
        .card-emerging:hover { border-color: #38bdf8; box-shadow: 0 8px 30px rgba(56,189,248,0.2); }
        .card-emerging .card-count { color: #f59e0b; }
    </style>
</head>
<body>
    <h1>📊 台股選股平台</h1>
    <p class="subtitle">更新時間：{{ update_time }}｜點擊策略卡片查看詳細結果</p>
    <a href="/monitor" style="display:inline-block;margin-bottom:20px;padding:10px 24px;background:#1e3a5f;color:#38bdf8;border-radius:8px;text-decoration:none;font-size:14px;font-weight:bold;border:1px solid #38bdf844;">📡 即時監控總覽（整合所有策略）</a>

    <div class="section-title">📈 上市櫃策略</div>
    <div class="grid">
        <a href="/strategy/1" class="card">
            <div class="card-icon">🔥</div>
            <div class="card-title">二手紅盤</div>
            <div class="card-desc">最近一個月內，連續兩個交易日漲停的股票</div>
            <div class="card-count">{{ counts[0] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/3" class="card">
            <div class="card-icon">📉</div>
            <div class="card-title">強勢股回檔</div>
            <div class="card-desc">最近3個月內任意5日漲幅≥30%，且目前從高點修正≥20%</div>
            <div class="card-count">{{ counts[1] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/4" class="card">
            <div class="card-icon">🀄</div>
            <div class="card-title">三手紅盤</div>
            <div class="card-desc">最近一個月內，連續三天漲停 或 連續三天累積漲幅≥30%</div>
            <div class="card-count">{{ counts[2] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/5" class="card">
            <div class="card-icon">🎰</div>
            <div class="card-title">四手紅盤</div>
            <div class="card-desc">最近一個月內，連續四天漲停 或 連續四天累積漲幅≥40%</div>
            <div class="card-count">{{ counts[3] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/6" class="card">
            <div class="card-icon">🔴</div>
            <div class="card-title">五手紅盤</div>
            <div class="card-desc">最近一個月內，連續五天累積漲幅≥50%</div>
            <div class="card-count">{{ counts[4] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/7" class="card">
            <div class="card-icon">⚠️</div>
            <div class="card-title">近兩個月處置股</div>
            <div class="card-desc">近兩個月曾被處置的股票，即時股價 vs 兩個月高點、10日線、20日線</div>
            <div class="card-count">{{ counts[5] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/14" class="card">
            <div class="card-icon">📅</div>
            <div class="card-title">處置股</div>
            <div class="card-desc">目前正在被處置的股票，今天是處置後第3到第5個交易日</div>
            <div class="card-count">{{ counts[6] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/15" class="card">
            <div class="card-icon">📈</div>
            <div class="card-title">KD高檔鈍化</div>
            <div class="card-desc">K值連續3日以上≥80，股價>20元，五日均量>500張，分初次/持續鈍化</div>
            <div class="card-count">{{ counts[7] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/16" class="card">
            <div class="card-icon">💹</div>
            <div class="card-title">營收連續成長</div>
            <div class="card-desc">連續3個月 YoY≥30% 且 MoM≥30%，股價>20元，五日均量>500張</div>
            <div class="card-count">{{ counts[8] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
        <a href="/strategy/17" class="card">
            <div class="card-icon">🗓️</div>
            <div class="card-title">週K 3K突破</div>
            <div class="card-desc">上一個完整週的週最高價突破前2週最高價，附週KD、季線/年線位置</div>
            <div class="card-count">{{ counts[9] }}</div>
            <div class="card-count-label">符合股票數</div>
        </a>
    </div>

    <div class="section-title">🔍 市場分析</div>
    <div class="grid">
        <a href="/funds_flow" class="card card-emerging">
            <div class="card-icon">💸</div>
            <div class="card-title">資金流向</div>
            <div class="card-desc">近5日外資+投信買賣超換算金額，按產業加總，互動式泡泡圖分析各產業資金動向</div>
            <div class="card-count">產業分析</div>
            <div class="card-count-label">互動式泡泡圖</div>
        </a>
        <a href="/market_signal" class="card card-emerging">
            <div class="card-icon">🌡️</div>
            <div class="card-title">市場溫度計</div>
            <div class="card-desc">融資餘額趨勢、融資維持率、大盤漲跌對比，燈號判斷市場是否到達買點</div>
            <div class="card-count">即時燈號</div>
            <div class="card-count-label">買點偵測</div>
        </a>
    </div>

    <p class="updated">資料來源：FinLab｜{{ update_time }}</p>
</body>
</html>
"""

DETAIL_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Microsoft JhengHei', sans-serif; background: #0f172a; color: #e2e8f0; padding: 30px; }
        .back { display: inline-block; margin-bottom: 20px; color: #38bdf8; text-decoration: none; font-size: 14px; }
        .back:hover { text-decoration: underline; }
        h1 { font-size: 22px; margin-bottom: 6px; color: #f8fafc; }
        .subtitle { color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
        .top-bar { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; flex-wrap: wrap; }
        .stat-box { display: inline-block; background: #1e293b; border-radius: 10px; padding: 8px 20px; }
        .stat-box .num { font-size: 22px; font-weight: bold; color: #38bdf8; }
        .stat-box .label { font-size: 12px; color: #94a3b8; }
        .btn-export { background: #059669; color: white; border: none; border-radius: 8px; padding: 8px 18px; cursor: pointer; font-size: 13px; font-family: inherit; }
        .btn-export:hover { background: #047857; }
        .table-wrap { overflow-x: auto; border-radius: 12px; max-height: calc(100vh - 180px); overflow-y: auto; }
        table { width: 100%; border-collapse: collapse; background: #1e293b; }
        thead { position: sticky; top: 0; z-index: 10; }
        thead tr { background: #0f172a; }
        th { padding: 12px 16px; text-align: left; font-size: 13px; color: #94a3b8; font-weight: 600; white-space: nowrap; border-bottom: 1px solid #334155; }
        td { padding: 11px 16px; font-size: 14px; border-top: 1px solid #334155; white-space: nowrap; }
        tr:hover td { background: #263548; }
        .gain { color: #4ade80; font-weight: bold; }
        .loss { color: #f87171; font-weight: bold; }
        .stock-id { color: #38bdf8; font-weight: bold; }
        .empty { text-align: center; color: #94a3b8; padding: 40px; background: #1e293b; border-radius: 12px; }
        .updated { text-align: center; color: #475569; font-size: 12px; margin-top: 20px; }
        .below-ma10 td { background: rgba(248, 113, 113, 0.08); }
        .below-ma10:hover td { background: rgba(248, 113, 113, 0.15) !important; }
        .search-box { padding: 8px 14px; border-radius: 8px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; font-size: 14px; width: 220px; outline: none; }
        .search-box:focus { border-color: #38bdf8; }
        .hidden-row { display: none !important; }
    </style>
</head>
<body>
    <a href="/" class="back">← 返回首頁</a>
    <h1>{{ icon }} {{ title }}</h1>
    <p class="subtitle">{{ desc }}</p>

    <div class="top-bar">
        <div class="stat-box">
            <div class="num" id="stock-count">{{ stocks|length }}</div>
            <div class="label">符合股票數</div>
        </div>
        {% if stocks %}
        <input type="text" class="search-box" id="search-input" placeholder="搜尋股票代號或名稱..." onkeyup="filterTable(this.value)">
        <button class="btn-export" onclick="exportCSV()">匯出 CSV</button>
        {% endif %}
    </div>

    {% if stocks %}
    <div class="table-wrap">
    <table id="main-table">
        <thead>
            <tr>
                {% for col in columns %}
                <th>{{ col }}</th>
                {% endfor %}
            </tr>
        </thead>
        <tbody>
            {% for s in stocks %}
            <tr {% if below_ma10_ids is defined and s['股票代號'] in below_ma10_ids %}class="below-ma10"{% endif %}>
                {% for col in columns %}
                <td class="
                    {% if col == '股票代號' %}stock-id
                    {% elif col == '即時股價' and below_ma10_ids is defined and s['股票代號'] in below_ma10_ids %}loss
                    {% elif col == '10日均線' and below_ma10_ids is defined and s['股票代號'] in below_ma10_ids %}loss
                    {% elif '漲幅' in col or '漲停' in col %}gain
                    {% elif '修正' in col %}loss
                    {% endif %}
                ">{{ s[col] }}</td>
                {% endfor %}
            </tr>
            {% endfor %}
        </tbody>
    </table>
    </div>
    {% else %}
    <div class="empty">❌ 沒有找到符合條件的股票</div>
    {% endif %}

    <p class="updated">資料來源：FinLab｜更新時間：{{ update_time }}</p>

<script>
function filterTable(val) {
    var q = val.toLowerCase();
    var rows = document.querySelectorAll("#main-table tbody tr");
    var count = 0;
    for (var i = 0; i < rows.length; i++) {
        var txt = rows[i].textContent.toLowerCase();
        if (txt.indexOf(q) !== -1) {
            rows[i].style.display = "";
            count++;
        } else {
            rows[i].style.display = "none";
        }
    }
    var el = document.getElementById("stock-count");
    if (el) el.textContent = count;
}

function exportCSV() {
    var table = document.getElementById('main-table');
    if (!table) return;
    var rows = table.querySelectorAll('tr');
    var lines = [];
    rows.forEach(function(row) {
        if (row.style.display === 'none') return;
        var cells = row.querySelectorAll('th, td');
        var rowData = Array.from(cells).map(function(cell) {
            var text = cell.textContent.trim().replace(/,/g, '，');
            return '"' + text + '"';
        });
        lines.push(rowData.join(','));
    });
    var csv = '\\ufeff' + lines.join('\\n');
    var blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = '{{ title }}_' + new Date().toISOString().slice(0,10) + '.csv';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}
</script>
</body>
</html>
"""


KD_DETAIL_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Microsoft JhengHei', sans-serif; background: #0f172a; color: #e2e8f0; padding: 30px; }
        .back { display: inline-block; margin-bottom: 20px; color: #38bdf8; text-decoration: none; font-size: 14px; }
        .back:hover { text-decoration: underline; }
        h1 { font-size: 22px; margin-bottom: 6px; color: #f8fafc; }
        .subtitle { color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
        .top-bar { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; flex-wrap: wrap; }
        .stat-box { display: inline-block; background: #1e293b; border-radius: 10px; padding: 8px 20px; }
        .stat-box .num { font-size: 22px; font-weight: bold; color: #38bdf8; }
        .stat-box .label { font-size: 12px; color: #94a3b8; }
        .btn-export { background: #059669; color: white; border: none; border-radius: 8px; padding: 8px 18px; cursor: pointer; font-size: 13px; font-family: inherit; }
        .btn-export:hover { background: #047857; }
        .search-box { padding: 8px 14px; border-radius: 8px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; font-size: 14px; width: 220px; outline: none; }
        .search-box:focus { border-color: #38bdf8; }
        .section-header { font-size: 16px; font-weight: bold; margin: 28px 0 10px 0; padding: 8px 14px; border-radius: 8px; }
        .section-first { background: #1c3b2e; color: #4ade80; border-left: 4px solid #4ade80; }
        .section-cont  { background: #3b1c1c; color: #f87171; border-left: 4px solid #f87171; }
        .table-wrap { overflow-x: auto; border-radius: 12px; margin-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; background: #1e293b; }
        thead tr { background: #0f172a; }
        th { padding: 12px 16px; text-align: left; font-size: 13px; color: #94a3b8; font-weight: 600; white-space: nowrap; border-bottom: 1px solid #334155; }
        td { padding: 11px 16px; font-size: 14px; border-top: 1px solid #334155; white-space: nowrap; }
        tr:hover td { background: #263548; }
        .stock-id { color: #38bdf8; font-weight: bold; }
        .empty { text-align: center; color: #94a3b8; padding: 20px; background: #1e293b; border-radius: 12px; margin-bottom: 10px; }
        .updated { text-align: center; color: #475569; font-size: 12px; margin-top: 20px; }
    </style>
</head>
<body>
    <a href="/" class="back">← 返回首頁</a>
    <h1>{{ icon }} {{ title }}</h1>
    <p class="subtitle">{{ desc }}</p>

    <div class="top-bar">
        <div class="stat-box">
            <div class="num">{{ first_stocks|length + cont_stocks|length }}</div>
            <div class="label">符合股票數</div>
        </div>
        <div class="stat-box">
            <div class="num" style="color:#4ade80">{{ first_stocks|length }}</div>
            <div class="label">初次鈍化</div>
        </div>
        <div class="stat-box">
            <div class="num" style="color:#f87171">{{ cont_stocks|length }}</div>
            <div class="label">持續鈍化</div>
        </div>
        <input type="text" class="search-box" id="search-input" placeholder="搜尋股票代號或名稱..." onkeyup="filterAll(this.value)">
        <button class="btn-export" onclick="exportCSV()">匯出 CSV</button>
    </div>

    <div class="section-header section-first">🟢 初次鈍化（今天剛好是第3天）</div>
    {% if first_stocks %}
    <div class="table-wrap">
    <table id="table-first">
        <thead><tr>{% for col in columns %}<th>{{ col }}</th>{% endfor %}</tr></thead>
        <tbody>
        {% for s in first_stocks %}
        <tr>
            {% for col in columns %}
            <td class="{% if col == '股票代號' %}stock-id{% endif %}">{{ s[col] }}</td>
            {% endfor %}
        </tr>
        {% endfor %}
        </tbody>
    </table>
    </div>
    {% else %}
    <div class="empty">目前無初次鈍化股票</div>
    {% endif %}

    <div class="section-header section-cont">🔴 持續鈍化（K值已連續超過3天≥80）</div>
    {% if cont_stocks %}
    <div class="table-wrap">
    <table id="table-cont">
        <thead><tr>{% for col in columns %}<th>{{ col }}</th>{% endfor %}</tr></thead>
        <tbody>
        {% for s in cont_stocks %}
        <tr>
            {% for col in columns %}
            <td class="{% if col == '股票代號' %}stock-id{% endif %}">{{ s[col] }}</td>
            {% endfor %}
        </tr>
        {% endfor %}
        </tbody>
    </table>
    </div>
    {% else %}
    <div class="empty">目前無持續鈍化股票</div>
    {% endif %}

    <p class="updated">資料來源：FinLab｜更新時間：{{ update_time }}</p>

<script>
function filterAll(val) {
    var q = val.toLowerCase();
    ["table-first","table-cont"].forEach(function(id){
        var rows = document.querySelectorAll("#"+id+" tbody tr");
        for (var i = 0; i < rows.length; i++) {
            rows[i].style.display = rows[i].textContent.toLowerCase().indexOf(q) !== -1 ? "" : "none";
        }
    });
}
function exportCSV() {
    var lines = [];
    var cols = {{ columns|tojson }};
    lines.push(cols.map(function(c){ return '"'+c+'"'; }).join(','));
    var allData = {{ (first_stocks + cont_stocks)|tojson }};
    allData.forEach(function(row){
        lines.push(cols.map(function(c){ return '"'+(row[c]||'').toString().replace(/,/g,'，')+'"'; }).join(','));
    });
    var csv = '﻿' + lines.join('\\n');
    var blob = new Blob([csv], {type:'text/csv;charset=utf-8;'});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'KD高檔鈍化_' + new Date().toISOString().slice(0,10) + '.csv';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
}
</script>
</body>
</html>
"""

FUNDS_FLOW_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>資金流向分析</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Microsoft JhengHei', sans-serif; background: #0f172a; color: #e2e8f0; padding: 30px; }
        .back { display: inline-block; margin-bottom: 20px; color: #38bdf8; text-decoration: none; font-size: 14px; }
        .back:hover { text-decoration: underline; }
        h1 { font-size: 22px; margin-bottom: 6px; color: #f8fafc; }
        .subtitle { color: #94a3b8; font-size: 13px; margin-bottom: 20px; }
        .stats-bar { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 20px; }
        .stat-pill { display: flex; align-items: center; gap: 8px; padding: 8px 20px; border-radius: 24px; font-size: 14px; font-weight: bold; }
        .stat-pill .num { font-size: 24px; font-weight: bold; }
        .pill-rising  { background: rgba(239,68,68,0.15);  border: 1px solid #ef4444; color: #fca5a5; }
        .pill-rotating{ background: rgba(251,191,36,0.15); border: 1px solid #f59e0b; color: #fcd34d; }
        .pill-waiting { background: rgba(100,116,139,0.15);border: 1px solid #475569; color: #94a3b8; }
        .pill-ebbing  { background: rgba(34,197,94,0.15);  border: 1px solid #22c55e; color: #86efac; }
        .chart-wrap { background: #1e293b; border-radius: 16px; padding: 20px; margin-bottom: 20px; border: 1px solid #334155; }
        .legend-bar { display: flex; gap: 20px; margin-bottom: 12px; font-size: 13px; color: #94a3b8; flex-wrap: wrap; align-items: center; }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .legend-dot { width: 13px; height: 13px; border-radius: 50%; }
        .quadrant-legend { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 16px; font-size: 12px; }
        .ql-item { padding: 8px 14px; border-radius: 8px; line-height: 1.4; }
        .ql-rising  { background: rgba(239,68,68,0.08);  border: 1px solid rgba(239,68,68,0.25); }
        .ql-ebbing  { background: rgba(34,197,94,0.08);  border: 1px solid rgba(34,197,94,0.25); }
        .ql-rotating{ background: rgba(251,191,36,0.08); border: 1px solid rgba(251,191,36,0.25); }
        .ql-waiting { background: rgba(100,116,139,0.08);border: 1px solid rgba(100,116,139,0.25); }
        .updated { text-align: center; color: #475569; font-size: 12px; margin-top: 20px; }
        .empty-msg { text-align: center; padding: 60px; color: #64748b; font-size: 15px; }
    </style>
</head>
<body>
    <a href="/" class="back">← 返回首頁</a>
    <h1>💸 資金流向分析</h1>
    <p class="subtitle">近5日外資+投信買賣超換算金額，按產業加總｜資料區間：{{ date_range }}｜更新：{{ update_time }}</p>

    <div class="stats-bar">
        <div class="stat-pill pill-rising">
            <span>🔺 漲潮</span><span class="num">{{ stats['漲潮'] }}</span><span>產業</span>
        </div>
        <div class="stat-pill pill-rotating">
            <span>🔄 輪動</span><span class="num">{{ stats['輪動'] }}</span><span>產業</span>
        </div>
        <div class="stat-pill pill-waiting">
            <span>⏸ 觀望</span><span class="num">{{ stats['觀望'] }}</span><span>產業</span>
        </div>
        <div class="stat-pill pill-ebbing">
            <span>🔻 退潮</span><span class="num">{{ stats['退潮'] }}</span><span>產業</span>
        </div>
    </div>

    <div class="chart-wrap">
        <div class="legend-bar">
            <div class="legend-item"><div class="legend-dot" style="background:#ef4444;"></div>資金流入（外資+投信買超）</div>
            <div class="legend-item"><div class="legend-dot" style="background:#22c55e;"></div>資金流出（外資+投信賣超）</div>
            <span style="color:#475569;">｜ 泡泡大小 = 累積金額絕對值</span>
        </div>
        <div id="bubble-chart" style="width:100%;height:600px;"></div>
        <div class="quadrant-legend">
            <div class="ql-item ql-rising">🔺 <b style="color:#fca5a5;">漲潮</b>（右上象限）：累積流入且加速，強勢吸金中</div>
            <div class="ql-item ql-rotating">🔄 <b style="color:#fcd34d;">輪動</b>（右下/左上）：資金輪動，累積與流速方向不一致</div>
            <div class="ql-item ql-waiting">⏸ <b style="color:#94a3b8;">觀望</b>：累積金額極小，籌碼沉澱、方向不明</div>
            <div class="ql-item ql-ebbing">🔻 <b style="color:#86efac;">退潮</b>（左下象限）：累積流出且加速，資金持續撤離</div>
        </div>
    </div>

    <script>
    var industries = {{ industries_json | safe }};

    if (!industries || industries.length === 0) {
        document.getElementById('bubble-chart').innerHTML = '<div class="empty-msg">暫無資料，請確認基礎資料已載入（先開啟首頁觸發初始化）</div>';
    } else {
        var maxAbs = Math.max.apply(null, industries.map(function(d){ return d.abs_cumul; }));
        var sizeRef = maxAbs > 0 ? (2.0 * maxAbs / (55 * 55)) : 0.01;

        var inflow  = industries.filter(function(d){ return d.cumul > 0; });
        var outflow = industries.filter(function(d){ return d.cumul <= 0; });

        function makeTrace(arr, color, colorLine, name) {
            return {
                x: arr.map(function(d){ return d.cumul; }),
                y: arr.map(function(d){ return d.avg; }),
                text: arr.map(function(d){ return d.industry; }),
                customdata: arr.map(function(d){ return [d.cumul, d.avg, d.category, d.abs_cumul]; }),
                mode: 'markers+text',
                type: 'scatter',
                name: name,
                marker: {
                    size: arr.map(function(d){ return d.abs_cumul; }),
                    sizemode: 'area',
                    sizeref: sizeRef,
                    sizemin: 10,
                    color: color,
                    line: { color: colorLine, width: 1.5 }
                },
                textposition: 'top center',
                textfont: { size: 11 },
                hovertemplate:
                    '<b>%{text}</b><br>' +
                    '5日累積：<b>%{customdata[0]:.2f} 億元</b><br>' +
                    '日均流速：<b>%{customdata[1]:.2f} 億/天</b><br>' +
                    '分類：%{customdata[2]}<br>' +
                    '累積絕對值：%{customdata[3]:.2f} 億<extra></extra>'
            };
        }

        var traceIn  = makeTrace(inflow,  'rgba(239,68,68,0.65)',  'rgba(239,68,68,0.9)',  '資金流入');
        var traceOut = makeTrace(outflow, 'rgba(34,197,94,0.65)',  'rgba(34,197,94,0.9)',  '資金流出');

        var layout = {
            paper_bgcolor: '#1e293b',
            plot_bgcolor:  '#0f172a',
            font: { color: '#e2e8f0', family: 'Microsoft JhengHei, sans-serif' },
            xaxis: {
                title: { text: '近5日累積資金流向（億元）', font: { size: 13 } },
                zeroline: true, zerolinecolor: '#64748b', zerolinewidth: 2,
                gridcolor: '#1e293b', tickfont: { size: 11 }
            },
            yaxis: {
                title: { text: '每日平均流速（億/天）', font: { size: 13 } },
                zeroline: true, zerolinecolor: '#64748b', zerolinewidth: 2,
                gridcolor: '#1e293b', tickfont: { size: 11 }
            },
            legend: { bgcolor: 'rgba(0,0,0,0)', bordercolor: '#334155', borderwidth: 1 },
            annotations: [
                { x: 0.99, y: 0.99, xref: 'paper', yref: 'paper', text: '漲潮', showarrow: false,
                  font: { color: 'rgba(239,68,68,0.3)', size: 36, family: 'Microsoft JhengHei' }, xanchor: 'right', yanchor: 'top' },
                { x: 0.01, y: 0.01, xref: 'paper', yref: 'paper', text: '退潮', showarrow: false,
                  font: { color: 'rgba(34,197,94,0.3)',  size: 36, family: 'Microsoft JhengHei' }, xanchor: 'left',  yanchor: 'bottom' },
                { x: 0.01, y: 0.99, xref: 'paper', yref: 'paper', text: '輪動', showarrow: false,
                  font: { color: 'rgba(251,191,36,0.3)', size: 36, family: 'Microsoft JhengHei' }, xanchor: 'left',  yanchor: 'top' },
                { x: 0.99, y: 0.01, xref: 'paper', yref: 'paper', text: '輪動', showarrow: false,
                  font: { color: 'rgba(251,191,36,0.3)', size: 36, family: 'Microsoft JhengHei' }, xanchor: 'right', yanchor: 'bottom' }
            ],
            margin: { t: 20, b: 70, l: 80, r: 20 }
        };

        Plotly.newPlot('bubble-chart', [traceIn, traceOut], layout, { responsive: true, displaylogo: false });
    }
    </script>
    <p class="updated">資料來源：FinLab（外資+投信三大法人）｜{{ update_time }}</p>
</body>
</html>
"""

MARKET_SIGNAL_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>市場溫度計</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Microsoft JhengHei', sans-serif; background: #0f172a; color: #e2e8f0; padding: 30px; }
        .back { display: inline-block; margin-bottom: 20px; color: #38bdf8; text-decoration: none; font-size: 14px; }
        .back:hover { text-decoration: underline; }
        h1 { font-size: 22px; margin-bottom: 6px; color: #f8fafc; }
        .subtitle { color: #94a3b8; font-size: 13px; margin-bottom: 28px; }
        .signal-box { display: flex; align-items: center; gap: 24px; background: #1e293b; border-radius: 16px; padding: 28px 32px; margin-bottom: 28px; border: 2px solid {{ signal_color }}44; }
        .signal-icon { font-size: 64px; line-height: 1; }
        .signal-label { font-size: 32px; font-weight: bold; color: {{ signal_color }}; }
        .signal-sub { font-size: 14px; color: #94a3b8; margin-top: 6px; }
        .grid3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-bottom: 28px; }
        .metric-card { background: #1e293b; border-radius: 12px; padding: 20px 24px; border: 1px solid #334155; }
        .metric-title { font-size: 13px; color: #94a3b8; margin-bottom: 10px; }
        .metric-value { font-size: 28px; font-weight: bold; color: #f8fafc; }
        .metric-unit { font-size: 13px; color: #64748b; margin-left: 4px; }
        .metric-na { font-size: 18px; color: #475569; }
        .section-title { font-size: 16px; font-weight: bold; color: #94a3b8; margin: 24px 0 12px 0; border-left: 3px solid #38bdf8; padding-left: 10px; }
        table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 12px; overflow: hidden; margin-bottom: 28px; }
        thead tr { background: #0f172a; }
        th { padding: 11px 16px; text-align: left; font-size: 13px; color: #94a3b8; font-weight: 600; border-bottom: 1px solid #334155; white-space: nowrap; }
        td { padding: 10px 16px; font-size: 14px; border-top: 1px solid #334155; white-space: nowrap; }
        tr:hover td { background: #263548; }
        .pos { color: #f87171; font-weight: bold; }
        .neg { color: #4ade80; font-weight: bold; }
        .neutral { color: #e2e8f0; }
        .badge-red { background: #7f1d1d; color: #fca5a5; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
        .badge-orange { background: #7c2d12; color: #fdba74; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
        .badge-yellow { background: #78350f; color: #fde68a; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
        .badge-green { background: #14532d; color: #86efac; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
        .badge-purple { background: #3b0764; color: #c4b5fd; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
        .high-alert-box { background: #1e293b; border-radius: 16px; padding: 20px 24px; margin-bottom: 28px; border: 2px solid #dc262644; }
        .high-alert-title { font-size: 14px; font-weight: bold; color: #f87171; margin-bottom: 12px; }
        .high-alert-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
        .error-box { background: #1e293b; border: 1px solid #dc2626; border-radius: 10px; padding: 16px 20px; color: #f87171; font-size: 13px; margin-bottom: 16px; }
        .updated { text-align: center; color: #475569; font-size: 12px; margin-top: 20px; }
        .legend { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; font-size: 13px; }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .compare-row td:first-child { color: #94a3b8; }
        .exceed { color: #4ade80; }
        .not-exceed { color: #f87171; }
    </style>
</head>
<body>
    <a href="/" class="back">← 返回首頁</a>
    <h1>🌡️ 市場溫度計</h1>
    <p class="subtitle">融資餘額趨勢 × 大盤漲跌 × 融資維持率燈號｜資料來源：證交所｜{{ update_time }}</p>

    {% if error %}
    <div class="error-box">⚠️ 資料載入部分失敗：{{ error }}</div>
    {% endif %}

    <!-- 燈號 -->
    <div class="signal-box">
        <div class="signal-icon">{{ signal }}</div>
        <div>
            <div class="signal-label">{{ signal_label }}</div>
            <div class="signal-sub">
                {{ signal_sub }}
                {% if maintenance_ratio is none %}（維持率資料暫無，以融資變化趨勢判斷）{% endif %}
            </div>
        </div>
    </div>

    <!-- 高檔警戒提示 -->
    {% if maintenance_ratio is not none and maintenance_ratio > 170 %}
    <div class="high-alert-box">
        <div class="high-alert-title">⚠️ 高檔警戒：融資維持率偏高，歷史上此區間後市修正機率大</div>
        <div class="high-alert-grid">
            <div style="text-align:center;padding:10px;background:#0f172a;border-radius:8px;">
                <div style="font-size:11px;color:#64748b;">🔴 極度過熱</div>
                <div style="font-size:13px;color:#f87171;font-weight:bold;">&gt; 195%</div>
            </div>
            <div style="text-align:center;padding:10px;background:#0f172a;border-radius:8px;">
                <div style="font-size:11px;color:#64748b;">🟠 過熱警戒</div>
                <div style="font-size:13px;color:#f97316;font-weight:bold;">180~195%</div>
            </div>
            <div style="text-align:center;padding:10px;background:#0f172a;border-radius:8px;">
                <div style="font-size:11px;color:#64748b;">🟡 偏高注意</div>
                <div style="font-size:13px;color:#fbbf24;font-weight:bold;">170~180%</div>
            </div>
            <div style="text-align:center;padding:10px;background:#0f172a;border-radius:8px;">
                <div style="font-size:11px;color:#64748b;">🟢 正常區間</div>
                <div style="font-size:13px;color:#4ade80;font-weight:bold;">150~170%</div>
            </div>
            <div style="text-align:center;padding:10px;background:#0f172a;border-radius:8px;">
                <div style="font-size:11px;color:#64748b;">💎 低檔買點</div>
                <div style="font-size:13px;color:#818cf8;font-weight:bold;">&lt; 150%</div>
            </div>
        </div>
    </div>
    {% endif %}

    <!-- 關鍵指標 -->
    <div class="grid3">
        <div class="metric-card">
            <div class="metric-title">今日融資餘額</div>
            {% if margin_balance is not none %}
            <div class="metric-value">{{ margin_balance }}<span class="metric-unit">億元</span></div>
            {% else %}
            <div class="metric-na">資料載入中...</div>
            {% endif %}
        </div>
        <div class="metric-card">
            <div class="metric-title">大盤融資維持率（估算）</div>
            {% if maintenance_ratio is not none %}
            <div class="metric-value" style="color:{% if maintenance_ratio > 195 %}#dc2626{% elif maintenance_ratio > 180 %}#f97316{% elif maintenance_ratio > 170 %}#fbbf24{% elif maintenance_ratio < 140 %}#818cf8{% elif maintenance_ratio < 150 %}#818cf8{% else %}#4ade80{% endif %}">
                {{ maintenance_ratio }}<span class="metric-unit">%</span>
            </div>
            {% else %}
            <div class="metric-na">API 未提供市值欄位</div>
            {% endif %}
        </div>
        <div class="metric-card">
            <div class="metric-title">融資20日變化幅度</div>
            {% set mc20 = margin_changes["20d"] %}
            {% if mc20 is not none %}
            <div class="metric-value {% if mc20 < 0 %}neg{% else %}pos{% endif %}">
                {% if mc20 > 0 %}+{% endif %}{{ mc20 }}<span class="metric-unit">%</span>
            </div>
            {% else %}
            <div class="metric-na">資料不足</div>
            {% endif %}
        </div>
    </div>

    <!-- 融資 vs 大盤對比 -->
    <div class="section-title">融資減少幅度 vs 大盤漲跌幅</div>
    <table>
        <thead>
            <tr>
                <th>期間</th>
                <th>融資餘額變化</th>
                <th>大盤漲跌</th>
                <th>融資減少 > 大盤跌幅</th>
                <th>說明</th>
            </tr>
        </thead>
        <tbody>
            {% for row in margin_vs_taiex %}
            <tr class="compare-row">
                <td>{{ row.period }}</td>
                <td class="{% if row.margin_change < 0 %}neg{% else %}pos{% endif %}">
                    {% if row.margin_change > 0 %}+{% endif %}{{ "%.2f"|format(row.margin_change) }}%
                </td>
                <td class="{% if row.taiex_change < 0 %}neg{% else %}pos{% endif %}">
                    {% if row.taiex_change > 0 %}+{% endif %}{{ "%.2f"|format(row.taiex_change) }}%
                </td>
                <td>
                    {% if row.margin_drop_exceeds %}
                    <span class="exceed">✅ 是（去槓桿訊號）</span>
                    {% else %}
                    <span class="not-exceed">❌ 否</span>
                    {% endif %}
                </td>
                <td style="color:#64748b;font-size:13px;">
                    {% if row.margin_change < 0 and row.taiex_change < 0 %}融資與大盤同步下跌{% elif row.margin_change < 0 and row.taiex_change >= 0 %}大盤持穩但融資仍在減少{% elif row.margin_change >= 0 %}融資持續擴張{% endif %}
                </td>
            </tr>
            {% else %}
            <tr><td colspan="5" style="text-align:center;color:#475569;padding:30px;">資料不足，無法計算</td></tr>
            {% endfor %}
        </tbody>
    </table>

    <!-- 融資各期變化 -->
    <div class="section-title">融資餘額變化幅度</div>
    <table>
        <thead>
            <tr><th>期間</th><th>融資變化</th><th>大盤漲跌</th></tr>
        </thead>
        <tbody>
            {% for days, key, label in [("5", "5d", "近5日"), ("10", "10d", "近10日"), ("20", "20d", "近20日")] %}
            {% set mc = margin_changes[key] %}
            {% set tc = taiex_changes[key] %}
            <tr>
                <td>{{ label }}</td>
                <td class="{% if mc is not none %}{% if mc < 0 %}neg{% else %}pos{% endif %}{% endif %}">
                    {% if mc is not none %}{% if mc > 0 %}+{% endif %}{{ "%.2f"|format(mc) }}%{% else %}—{% endif %}
                </td>
                <td class="{% if tc is not none %}{% if tc < 0 %}neg{% else %}pos{% endif %}{% endif %}">
                    {% if tc is not none %}{% if tc > 0 %}+{% endif %}{{ "%.2f"|format(tc) }}%{% else %}—{% endif %}
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>

    <!-- 燈號說明 -->
    <div class="section-title">燈號說明</div>
    <table>
        <thead><tr><th>燈號</th><th>維持率條件</th><th>意義</th></tr></thead>
        <tbody>
            <tr><td>🔴 極度過熱</td><td>維持率 &gt; 195%</td><td style="color:#f87171;">歷史最危險區間，強烈建議減碼，暴跌機率高</td></tr>
            <tr><td>🟠 過熱警戒</td><td>維持率 180~195%</td><td style="color:#f97316;">槓桿過高，注意風險，可逐步獲利了結</td></tr>
            <tr><td>🟡 偏高注意</td><td>維持率 170~180%</td><td style="color:#fbbf24;">偏高區間，留意回檔，謹慎追高</td></tr>
            <tr><td>🟢 正常</td><td>維持率 150~170%</td><td style="color:#4ade80;">槓桿在安全區間，市場健康</td></tr>
            <tr><td>💎 低檔買點</td><td>維持率 &lt; 150%（&lt;140% 為強力買點）</td><td style="color:#818cf8;">籌碼洗乾淨，歷史每次都是重要買點</td></tr>
        </tbody>
    </table>

    <!-- 高檔歷史對照表 -->
    <div class="section-title">⚠️ 高檔歷史對照表（維持率過高 → 後市大跌）</div>
    <table>
        <thead>
            <tr><th>時期</th><th>維持率</th><th>背景事件</th><th>後市結果</th></tr>
        </thead>
        <tbody>
            {% for rec in high_history_records %}
            <tr>
                <td style="font-weight:bold;">{{ rec.period }}</td>
                <td>
                    {% if rec.ratio == "198%" or rec.ratio == "極高" %}
                    <span class="badge-red">{{ rec.ratio }}</span>
                    {% else %}
                    <span class="badge-orange">{{ rec.ratio }}</span>
                    {% endif %}
                </td>
                <td>{{ rec.event }}</td>
                <td style="font-size:13px;color:#f87171;font-weight:bold;">{{ rec.outcome }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>

    <!-- 低檔歷史紀錄 -->
    <div class="section-title">💎 過去20年低於140%/150%歷史紀錄（每次都是重要買點）</div>
    <table>
        <thead>
            <tr><th>期間</th><th>維持率水位</th><th>背景事件</th><th>歷史意義</th></tr>
        </thead>
        <tbody>
            {% for rec in history_records %}
            <tr>
                <td>{{ rec.period }}</td>
                <td>
                    {% if rec.level == "< 140%" %}
                    <span class="badge-purple">{{ rec.level }}</span>
                    {% else %}
                    <span class="badge-yellow">{{ rec.level }}</span>
                    {% endif %}
                </td>
                <td>{{ rec.event }}</td>
                <td style="font-size:13px;color:#94a3b8;">{{ rec.note }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>

    <p class="updated">資料來源：證交所 MI_MARGN API（融資）＋ Yahoo Finance（大盤）｜{{ update_time }}</p>
</body>
</html>
"""

FUGLE_API_KEY = "NmY0NjFhNjgtZjI2NC00N2Y5LTg5ODEtNDMwYmNkZTdhNzVmIDFmMDY0MzNkLTc1NDctNGE2NS1hNjI5LTM4ZDI1ZGE3ZGM1NA=="

_realtime_cache = {"prices": {}, "time": None}

def get_realtime_prices(stock_ids):
    """用 Fugle API 抓即時股價（5分鐘快取）"""
    now = datetime.now().replace(tzinfo=None)
    if _realtime_cache["time"] and (now - _realtime_cache["time"]).total_seconds() < 300:
        return _realtime_cache["prices"]

    prices = {}
    headers = {"X-API-KEY": FUGLE_API_KEY}
    for sid in stock_ids:
        try:
            url = f"https://api.fugle.tw/marketdata/v1.0/stock/intraday/quote/{sid}"
            resp = requests.get(url, headers=headers, timeout=5, verify=False)
            if resp.status_code == 200:
                d = resp.json()
                price = d.get("closePrice") or d.get("lastPrice") or d.get("referencePrice")
                t = d.get("lastUpdated", "")
                if price:
                    prices[sid] = {"price": float(price), "time": str(t)[:16]}
        except:
            continue

    _realtime_cache["prices"] = prices
    _realtime_cache["time"] = now
    return prices

def get_all_data():
    finlab.login(api_token=FINLAB_API_KEY)

    today = datetime.today()
    start_3m = (today - timedelta(days=90)).strftime("%Y-%m-%d")

    # 用 FinLab 取兩個月內處置股歷史（上市+上櫃全包）
    two_months_ago = (today - timedelta(days=60)).strftime("%Y-%m-%d")
    disposal_stocks_2m = {}
    try:
        disp_df = data.get("disposal_information")
        for _, row in disp_df.iterrows():
            try:
                sid   = clean_stock_id(str(row.get("stock_id", "")))
                name  = str(row.get("證券名稱", "")).strip()
                start = str(row.get("處置開始時間", ""))[:10]
                end   = str(row.get("處置結束時間", ""))[:10]
                if not sid or start < two_months_ago:
                    continue
                if not is_valid_stock(sid):
                    continue
                period = f"{start}~{end}" if end else start
                if sid not in disposal_stocks_2m:
                    disposal_stocks_2m[sid] = {"name": name, "period": period}
            except:
                continue
        print(f"FinLab 兩個月內處置股：{len(disposal_stocks_2m)} 檔")
    except Exception as e:
        print(f"FinLab disposal_information 失敗: {e}")

    # 存進全域，供即時策略12使用
    global _global_disposal_2m
    _global_disposal_2m = disposal_stocks_2m

    start_1m = (today - timedelta(days=30)).strftime("%Y-%m-%d")
    end_date = today.strftime("%Y-%m-%d")

    data.date_range = (start_3m, end_date)
    close = data.get("price:收盤價")
    high  = data.get("price:最高價")
    low   = data.get("price:最低價")
    stock_info = data.get("company_basic_info")
    name_dict = stock_info.set_index("stock_id")["公司簡稱"].to_dict()
    industry_dict = stock_info.set_index("stock_id")["產業類別"].to_dict()

    global _global_industry_dict, _global_name_dict
    _global_industry_dict = industry_dict
    _global_name_dict = name_dict

    close_df = pd.DataFrame(close.values, index=pd.to_datetime(close.index.astype(str)), columns=close.columns)
    high_df  = pd.DataFrame(high.values,  index=pd.to_datetime(high.index.astype(str)),  columns=high.columns)
    low_df   = pd.DataFrame(low.values,   index=pd.to_datetime(low.index.astype(str)),   columns=low.columns)

    # 釋放原始資料節省記憶體
    del close, high, low, stock_info

    close_3m = close_df[close_df.index >= pd.to_datetime(start_3m)]
    high_3m  = high_df[high_df.index   >= pd.to_datetime(start_3m)]
    low_3m   = low_df[low_df.index     >= pd.to_datetime(start_3m)]

    # 過濾20元以下的股票（3個月資料）
    latest_close_3m = close_3m.iloc[-1]
    valid_stocks_3m = latest_close_3m[latest_close_3m > 20].index.tolist()
    close_3m = close_3m[valid_stocks_3m]
    high_3m  = high_3m[[c for c in valid_stocks_3m if c in high_3m.columns]]
    low_3m   = low_3m[[c for c in valid_stocks_3m if c in low_3m.columns]]

    # 存進全域
    global _global_close_3m, _global_high_3m, _global_low_3m
    _global_close_3m = close_3m
    _global_high_3m  = high_3m
    _global_low_3m   = low_3m

    # 載入成交量（供 KD 策略使用）
    volume_raw = data.get("price:成交股數")
    volume_df2 = pd.DataFrame(volume_raw.values, index=pd.to_datetime(volume_raw.index.astype(str)), columns=volume_raw.columns)
    volume_3m = volume_df2[volume_df2.index >= pd.to_datetime(start_3m)]
    del volume_raw, volume_df2
    global _global_volume_3m
    _global_volume_3m = volume_3m

    close_1m = close_df[close_df.index >= pd.to_datetime(start_1m)]

    # 過濾20元以下的股票（全策略適用）
    latest_close = close_1m.iloc[-1]
    valid_stocks = latest_close[latest_close > 20].index.tolist()
    close_1m = close_1m[valid_stocks]
    print(f"過濾20元以下後剩餘股票數: {len(valid_stocks)}")

    # 釋放大型 DataFrame 節省記憶體
    del close_df

    def is_strong_day(stock, date, df_close, df_high, df_low, df_open=None):
        """判斷是否為強勢漲停日：一價到底(高低差≤2%) 或 開盤即漲停"""
        try:
            c = df_close[stock].loc[date]
            h = df_high[stock].loc[date]
            l = df_low[stock].loc[date]
            hl_diff = (h - l) / l if l > 0 else 1
            if hl_diff <= 0.02:
                return True
            if df_open is not None:
                o = df_open[stock].loc[date]
                prev_c = df_close[stock].iloc[df_close.index.get_loc(date) - 1]
                if prev_c > 0 and (o - prev_c) / prev_c >= 0.095:
                    return True
        except:
            pass
        return False

    # 策略一：二手紅盤（最近一個月）
    daily_return_1m = close_1m.pct_change()
    is_limit_up = daily_return_1m >= 0.095
    consecutive = is_limit_up & is_limit_up.shift(1)

    s1 = []
    for stock in consecutive.columns:
        dates = consecutive.index[consecutive[stock]]
        for date in dates:
            prev_idx = is_limit_up.index.get_loc(date) - 1
            prev_date = is_limit_up.index[prev_idx]
            s1.append({
                "股票代號": stock, "股票名稱": name_dict.get(stock, ""),
                "產業別": industry_dict.get(stock, ""),
                "第一天漲停日": str(prev_date)[:10], "第二天漲停日": str(date)[:10],
                "第一天收盤": round(close_1m[stock].loc[prev_date], 2),
                "第二天收盤": round(close_1m[stock].loc[date], 2),
                "目前收盤價": round(close_1m[stock].dropna().iloc[-1], 2),
            })
    s1.sort(key=lambda x: x["第二天漲停日"], reverse=True)

    s2 = []  # 策略二已移除

    # 策略三：強勢股回檔（最近3個月內5日漲30%，從高點回檔20%）
    daily_return_3m = close_3m.pct_change()
    s3 = []
    for stock in daily_return_3m.columns:
        series = daily_return_3m[stock].dropna()
        if len(series) < 5:
            continue
        rolling_5 = (1 + series).rolling(5).apply(lambda x: x.prod(), raw=True) - 1
        max_gain = rolling_5.max()
        if max_gain < 0.30:
            continue
        best_end_date = rolling_5.idxmax()
        idx = series.index.get_loc(best_end_date)
        segment = close_3m[stock].iloc[max(0, idx-4):idx+1]
        actual_gain = (segment.iloc[-1] / segment.iloc[0]) - 1
        if actual_gain < 0.30 or segment.index[0] < pd.to_datetime(start_3m):
            continue
        peak_price = segment.max()
        current_price = close_3m[stock].dropna().iloc[-1]
        drawdown = (current_price - peak_price) / peak_price
        if drawdown <= -0.20:
            s3.append({
                "股票代號": stock, "股票名稱": name_dict.get(stock, ""),
                "5日最大漲幅": f"{actual_gain*100:.1f}%",
                "漲幅起始日": str(segment.index[0])[:10],
                "漲幅結束日": str(segment.index[-1])[:10],
                "當時最高價": round(peak_price, 2),
                "目前股價": round(current_price, 2),
                "從高點修正": f"{drawdown*100:.1f}%",
            })
    s3.sort(key=lambda x: float(x["從高點修正"].replace("%", "")))

    # 策略四：三手紅盤（最近一個月，連續三天漲停 或 三天漲幅≥25%，每股只出現一次）
    daily_return_1m = close_1m.pct_change()
    s4_dict = {}
    for stock in daily_return_1m.columns:
        series = daily_return_1m[stock].dropna()
        if len(series) < 3:
            continue
        is_lu = series >= 0.095
        rolling_3 = (1 + series).rolling(3).apply(lambda x: x.prod(), raw=True) - 1
        consec3 = is_lu & is_lu.shift(1) & is_lu.shift(2)

        for date in series.index[rolling_3 >= 0.30]:
            idx = series.index.get_loc(date)
            if idx < 2:
                continue
            d1, d2, d3 = series.index[idx-2], series.index[idx-1], series.index[idx]
            gain = rolling_3.loc[date]
            cond = "連續三天漲停" if (is_lu.loc[d1] and is_lu.loc[d2] and is_lu.loc[d3]) else "三天漲幅≥30%"
            if stock not in s4_dict or gain > float(s4_dict[stock]["三日累積漲幅"].replace("%","")):
                s4_dict[stock] = {
                    "股票代號": stock, "股票名稱": name_dict.get(stock, ""),
                    "產業別": industry_dict.get(stock, ""),
                    "觸發條件": cond,
                    "第一天": str(d1)[:10], "第二天": str(d2)[:10], "第三天": str(d3)[:10],
                    "第一天收盤": round(close_1m[stock].loc[d1], 2),
                    "第二天收盤": round(close_1m[stock].loc[d2], 2),
                    "第三天收盤": round(close_1m[stock].loc[d3], 2),
                    "三日累積漲幅": f"{gain*100:.1f}%",
                    "目前收盤價": round(close_1m[stock].dropna().iloc[-1], 2),
                }

    s4 = list(s4_dict.values())
    s4.sort(key=lambda x: x["第三天"], reverse=True)

    # 策略五：四手紅盤（最近一個月，連續四天漲停 或 四天漲幅≥30%，每股只出現一次）
    s5_dict = {}
    for stock in daily_return_1m.columns:
        series = daily_return_1m[stock].dropna()
        if len(series) < 4:
            continue
        is_lu = series >= 0.095
        rolling_4 = (1 + series).rolling(4).apply(lambda x: x.prod(), raw=True) - 1

        for date in series.index[rolling_4 >= 0.40]:
            idx = series.index.get_loc(date)
            if idx < 3:
                continue
            d1, d2, d3, d4 = series.index[idx-3], series.index[idx-2], series.index[idx-1], series.index[idx]
            gain = rolling_4.loc[date]
            cond = "連續四天漲停" if (is_lu.loc[d1] and is_lu.loc[d2] and is_lu.loc[d3] and is_lu.loc[d4]) else "四天漲幅≥40%"
            if stock not in s5_dict or gain > float(s5_dict[stock]["四日累積漲幅"].replace("%","")):
                s5_dict[stock] = {
                    "股票代號": stock, "股票名稱": name_dict.get(stock, ""),
                    "產業別": industry_dict.get(stock, ""),
                    "觸發條件": cond,
                    "第一天": str(d1)[:10], "第二天": str(d2)[:10], "第三天": str(d3)[:10], "第四天": str(d4)[:10],
                    "第一天收盤": round(close_1m[stock].loc[d1], 2),
                    "第四天收盤": round(close_1m[stock].loc[d4], 2),
                    "四日累積漲幅": f"{gain*100:.1f}%",
                    "目前收盤價": round(close_1m[stock].dropna().iloc[-1], 2),
                }

    s5 = list(s5_dict.values())
    s5.sort(key=lambda x: x["第四天"], reverse=True)

    # 策略六：五手紅盤（最近一個月，五天漲幅≥50%，每支股票只出現一次，保留漲幅最大那段）
    s6_dict = {}
    for stock in daily_return_1m.columns:
        series = daily_return_1m[stock].dropna()
        if len(series) < 5:
            continue

        rolling_5 = (1 + series).rolling(5).apply(lambda x: x.prod(), raw=True) - 1
        dates = series.index[rolling_5 >= 0.50]

        for date in dates:
            idx = series.index.get_loc(date)
            if idx < 4:
                continue
            gain = rolling_5.loc[date]
            # 每支股票只保留漲幅最大的那筆
            if stock not in s6_dict or gain > float(s6_dict[stock]["五日累積漲幅"].replace("%","")):
                d1 = series.index[idx-4]
                d5 = series.index[idx]
                s6_dict[stock] = {
                    "股票代號": stock, "股票名稱": name_dict.get(stock, ""),
                    "產業別": industry_dict.get(stock, ""),
                    "第一天": str(d1)[:10], "第五天": str(d5)[:10],
                    "第一天收盤": round(close_1m[stock].loc[d1], 2),
                    "第五天收盤": round(close_1m[stock].loc[d5], 2),
                    "五日累積漲幅": f"{gain*100:.1f}%",
                    "目前收盤價": round(close_1m[stock].dropna().iloc[-1], 2),
                }

    s6 = list(s6_dict.values())
    s6.sort(key=lambda x: x["第五天"], reverse=True)

    # 去重：股票只出現在最高等級（五手 > 四手 > 三手 > 二手）
    s6_stocks = {x["股票代號"] for x in s6}
    s5_stocks = {x["股票代號"] for x in s5}
    s4_stocks = {x["股票代號"] for x in s4}
    s5 = [x for x in s5 if x["股票代號"] not in s6_stocks]
    s4 = [x for x in s4 if x["股票代號"] not in s6_stocks and x["股票代號"] not in s5_stocks]
    s1 = [x for x in s1 if x["股票代號"] not in s6_stocks and x["股票代號"] not in s5_stocks and x["股票代號"] not in s4_stocks]

    # 策略七：懶載入，點進頁面才計算（避免啟動 timeout）
    s7 = []

    # 策略七B：處置股（使用 FinLab disposal_information）
    s7b = []
    try:
        import re
        low_3m = _global_low_3m  # 盤中最低價

        # 用 FinLab 取目前正在處置中的股票（上市+上櫃）
        today_str = date.today().strftime("%Y-%m-%d")
        today_ts  = pd.Timestamp(today_str)
        disposal_today = {}
        try:
            disp_df_now = data.get("disposal_information")
            for _, row in disp_df_now.iterrows():
                try:
                    sid   = clean_stock_id(str(row.get("stock_id", "")))
                    name  = str(row.get("證券名稱", "")).strip()
                    start = str(row.get("處置開始時間", ""))[:10]
                    end   = str(row.get("處置結束時間", ""))[:10]
                    if not sid or not end or not is_valid_stock(sid):
                        continue
                    if pd.Timestamp(end) < today_ts:
                        continue  # 已出關
                    period = f"{start}~{end}"
                    # 同一檔有多筆時，保留 start 最新的那筆（最新一次處置）
                    if sid not in disposal_today or start > disposal_today[sid].get("_start", ""):
                        disposal_today[sid] = {"name": name, "period": period, "_start": start}
                except:
                    continue
            print(f"FinLab 即時處置股：{len(disposal_today)} 檔（上市+上櫃）")
        except Exception as e:
            print(f"FinLab disposal_information 失敗: {e}")

        def parse_period(period_str):
            """解析處置期間，支援民國年/西元年、/或-分隔，回傳 (start_ts, end_ts, period_ad)"""
            period_str = period_str.replace(" ", "").replace("～", "~")
            parts = period_str.split("~")
            if len(parts) != 2:
                return None, None, period_str
            def to_ts(s):
                s = s.strip().replace("-", "/")
                p = s.split("/")
                if len(p) != 3:
                    raise ValueError(f"無法解析: {s}")
                y, m, d = p
                if len(y) == 3:  # 民國年
                    return pd.Timestamp(int(y)+1911, int(m), int(d))
                return pd.Timestamp(int(y), int(m), int(d))
            def to_display(s):
                s = s.strip().replace("-", "/")
                p = s.split("/")
                if len(p) == 3 and len(p[0]) == 3:
                    return f"{int(p[0])+1911}/{p[1]}/{p[2]}"
                return s
            try:
                start_ts = to_ts(parts[0])
                end_ts   = to_ts(parts[1])
                period_ad = f"{to_display(parts[0])}~{to_display(parts[1])}"
                return start_ts, end_ts, period_ad
            except Exception as e:
                return None, None, period_str

        for stock_id, info in disposal_today.items():
            try:
                stock_name  = info.get("name", "")
                period_raw  = info.get("period", "")
                start_date, end_date_ts, date_period_ad = parse_period(period_raw)
                if start_date is None or end_date_ts is None:
                    print(f"  {stock_id} 日期格式錯誤: {repr(period_raw)}")
                    continue
                end_date_str = end_date_ts.strftime("%Y/%m/%d")

                # 過濾已出關的股票（出關日早於今天才過濾）
                if end_date_ts < pd.Timestamp(today.date()):
                    continue

                if stock_id not in close_3m.columns:
                    if stock_id in ["7711", "1591"]:
                        print(f"  [{stock_id}] 不在 close_3m")
                    continue
                prices = close_3m[stock_id].dropna()
                if len(prices) < 10:
                    print(f"  跳過 {stock_id}：資料不足10筆({len(prices)}筆)")
                    continue

                trading_days = prices.index[prices.index >= start_date]
                today_ts = pd.Timestamp(today)
                today_idx = len(trading_days) + 1 if len(trading_days) > 0 and trading_days[-1] < today_ts else len(trading_days)

                print(f"  {stock_id} 開始:{str(start_date)[:10]} 交易天數:{len(trading_days)} 估計今天第{today_idx}天")
                if stock_id == "7711":
                    h_debug = high_3m[stock_id].dropna() if stock_id in high_3m.columns else None
                    if h_debug is not None:
                        pre_debug = h_debug[h_debug.index < start_date]
                        print(f"  [7711debug] 處置前最後10筆最高價: {pre_debug.tail(10).to_dict()}")
                        print(f"  [7711debug] 前10日最高點: {pre_debug.tail(10).max()}")

                ma10 = prices.rolling(10, min_periods=5).mean()
                ma20 = prices.rolling(20, min_periods=10).mean()
                hist_price = prices.iloc[-1]
                current_ma10 = ma10.iloc[-1]
                current_ma20 = ma20.iloc[-1]
                # 處置前20日高點（處置開始日不含，取之前最近20個交易日）
                if stock_id in high_3m.columns:
                    h = high_3m[stock_id].dropna()
                    pre_highs = h[h.index < start_date]
                    if len(pre_highs) == 0:
                        # start_date 可能是非交易日，往前找
                        pre_highs = h[h.index <= start_date].iloc[:-1] if len(h[h.index <= start_date]) > 0 else h.iloc[:0]
                    high_10d = pre_highs.iloc[-10:].max() if len(pre_highs) > 0 else h.max()
                else:
                    pre_prices = prices[prices.index < start_date]
                    high_10d = pre_prices.iloc[-10:].max() if len(pre_prices) > 0 else prices.max()

                # 處置期間最低點（用盤中最低價）
                low_day = None
                low_val = None
                if stock_id in low_3m.columns:
                    low_series = low_3m[stock_id].dropna()
                    disposal_lows = low_series[low_series.index >= start_date]
                    if len(disposal_lows) > 0:
                        low_val = round(disposal_lows.min(), 2)
                        low_day_idx = disposal_lows.values.argmin()
                        low_day = low_day_idx + 1  # 第幾天（從1開始）

                low_display = f"{low_val}（第{low_day}天）" if low_val is not None else "-"

                # 回檔率 = 現在股價 / 處置前高點
                if hist_price and high_10d and high_10d > 0:
                    pullback_pct = round((hist_price / high_10d - 1) * 100, 1)
                    pullback_display = f"{pullback_pct}%"
                else:
                    pullback_display = "-"

                if pd.isna(current_ma10) or pd.isna(current_ma20):
                    continue

                # 過濾 20 元以下
                if hist_price < 20:
                    continue

                s7b.append({
                    "股票代號": stock_id,
                    "股票名稱": stock_name,
                    "處置期間": date_period_ad,
                    "出關日": (end_date_ts + pd.tseries.offsets.BDay(1)).strftime("%Y/%m/%d"),
                    "處置第幾天": f"第{today_idx}天",
                    "即時股價": round(hist_price, 2),
                    "昨收": round(hist_price, 2),
                    "處置前高點": round(high_10d, 2),
                    "處置期間最低": low_display,
                    "回檔率": pullback_display,
                    "_low_val": low_val,
                    "10日均線": round(current_ma10, 2),
                    "20日均線": round(current_ma20, 2),
                    "_below_ma10": hist_price < current_ma10,
                    "_end_date": end_date_ts,
                    "_stock_id": stock_id,
                })
            except:
                continue

        s7b.sort(key=lambda x: x["_end_date"])

        # 批次抓即時股價（Fugle）
        s7b_ids = [x["_stock_id"] for x in s7b]
        if s7b_ids:
            rt_prices = get_realtime_prices(s7b_ids)
            for item in s7b:
                item.pop("_end_date", None)
                sid = item.pop("_stock_id")
                rt = rt_prices.get(sid, {})
                rt_price = rt.get("price", None)
                item["即時股價"] = rt_price if rt_price else item["昨收"]

                # 用即時股價重新計算10/20日均線（把今天即時價接在歷史序列後面）
                if rt_price and sid in close_3m.columns:
                    try:
                        hist = close_3m[sid].dropna()
                        today_ts = pd.Timestamp(datetime.today().date())
                        if hist.index[-1] < today_ts:
                            new_row = pd.Series([rt_price], index=[today_ts])
                            prices_with_today = pd.concat([hist, new_row])
                        else:
                            prices_with_today = hist.copy()
                            prices_with_today.iloc[-1] = rt_price
                        new_ma10 = round(prices_with_today.rolling(10).mean().iloc[-1], 2)
                        new_ma20 = round(prices_with_today.rolling(20).mean().iloc[-1], 2)
                        if sid in high_3m.columns:
                            h = high_3m[sid].dropna()
                            hist_high = h.iloc[-20:].max() if len(h) >= 20 else h.max()
                        else:
                            hist_high = prices_with_today.iloc[-20:].max()
                        high_10d = round(max(hist_high, rt_price), 2)
                        item["10日均線"] = new_ma10
                        item["20日均線"] = new_ma20
                        item["處置前高點"] = high_10d
                        # 處置期間最低：和即時股價比較，取較低者
                        low_val = item.get("_low_val")
                        if low_val is not None:
                            if rt_price < low_val:
                                low_val = rt_price
                                item["處置期間最低"] = f"{round(low_val, 2)}（今天）"
                                item["_low_val"] = low_val
                        else:
                            low_val = rt_price
                            item["處置期間最低"] = f"{round(low_val, 2)}（今天）"
                            item["_low_val"] = low_val
                        # 回檔率重算：用即時股價 / 處置前高點
                        if high_10d > 0:
                            pullback_pct = round((rt_price / high_10d - 1) * 100, 1)
                            item["回檔率"] = f"{pullback_pct}%"
                        item["_below_ma10"] = rt_price < new_ma10
                    except Exception as e:
                        print(f"重新計算均線失敗 {sid}: {e}")
                item.pop("_low_val", None)

        print(f"處置第五天: {len(s7b)}筆")
    except Exception as e:
        print(f"處置第五天錯誤: {e}")
        s7b = []

    # 策略十五：KD高檔鈍化
    s15 = []
    try:
        common_stocks = [s for s in close_3m.columns if s in high_3m.columns and s in low_3m.columns]
        c3 = close_3m[common_stocks]
        h3 = high_3m[common_stocks]
        l3 = low_3m[common_stocks]

        low_min_9  = l3.rolling(9, min_periods=1).min()
        high_max_9 = h3.rolling(9, min_periods=1).max()
        denom = (high_max_9 - low_min_9)
        denom[denom == 0] = float('nan')
        rsv = ((c3 - low_min_9) / denom * 100).clip(0, 100).fillna(50)

        k_df = rsv.ewm(alpha=1/3, adjust=False).mean()
        d_df = k_df.ewm(alpha=1/3, adjust=False).mean()

        for stock in common_stocks:
            try:
                if not is_valid_stock(stock):
                    continue
                above_80 = (k_df[stock] >= 80)
                if not above_80.iloc[-1]:
                    continue
                days = 0
                for v in reversed(above_80.values):
                    if v:
                        days += 1
                    else:
                        break
                if days < 3:
                    continue

                latest_close = close_3m[stock].dropna().iloc[-1]
                if pd.isna(latest_close) or latest_close <= 20:
                    continue

                if stock not in volume_3m.columns:
                    continue
                vol = volume_3m[stock].dropna()
                if len(vol) < 5 or vol.iloc[-5:].mean() <= 500:
                    continue

                category = "初次鈍化" if days == 3 else "持續鈍化"
                s15.append({
                    "類型": category,
                    "股票代號": stock,
                    "股票名稱": name_dict.get(stock, ""),
                    "產業別": industry_dict.get(stock, ""),
                    "目前K值": round(k_df[stock].iloc[-1], 1),
                    "目前D值": round(d_df[stock].iloc[-1], 1),
                    "連續天數": days,
                    "今日收盤價": round(latest_close, 2),
                })
            except:
                continue

        s15.sort(key=lambda x: (0 if x["類型"] == "初次鈍化" else 1, -x["連續天數"]))
        print(f"KD高檔鈍化: {len(s15)}筆")
    except Exception as e:
        print(f"策略十五錯誤: {e}")
        s15 = []

    # 存進全域供監控頁面使用
    global _global_s1, _global_s3, _global_s4, _global_s5, _global_s6, _global_s7, _global_s15
    _global_s1  = s1
    _global_s3  = s3
    _global_s4  = s4
    _global_s5  = s5
    _global_s6  = s6
    _global_s7  = s7
    _global_s15 = s15

    return s1, s2, s3, s4, s5, s6, s7, s7b, s15



# 快取資料
_cache = {"data": None, "time": None}
_global_disposal_2m = {}
_global_close_3m = None
_global_high_3m = None
_global_low_3m = None
_global_volume_3m = None
_global_name_dict = {}
_global_industry_dict = {}
_global_s1 = []
_global_s3 = []
_global_s4 = []
_global_s5 = []
_global_s6 = []
_global_s7 = []
_global_s15 = []
_funds_flow_cache = {"data": None, "time": None}
_market_signal_cache = {"data": None, "time": None}

# 過去20年融資維持率低於140%/150%歷史紀錄
MARGIN_HISTORY_RECORDS = [
    {"period": "2001-09~2001-11", "level": "< 140%", "event": "美國911事件",      "note": "指數在2001/9底反彈逾20%"},
    {"period": "2002-07~2002-10", "level": "< 150%", "event": "安隆弊案/道瓊崩跌", "note": "台股在10月觸底大反彈"},
    {"period": "2004-03~2004-05", "level": "< 150%", "event": "319槍擊案",         "note": "恐慌性賣壓後快速收復"},
    {"period": "2008-09~2009-03", "level": "< 140%", "event": "金融海嘯",          "note": "2009/3 台股觸底後漲逾80%"},
    {"period": "2011-08~2012-01", "level": "< 150%", "event": "歐債危機",          "note": "2012/1 底部後一年漲逾30%"},
    {"period": "2015-07~2016-02", "level": "< 150%", "event": "中國股災/人民幣貶值","note": "2016/2 後大盤反彈回前高"},
    {"period": "2018-10~2019-01", "level": "< 150%", "event": "美中貿易戰",        "note": "2019年全年台股漲23%"},
    {"period": "2020-02~2020-05", "level": "< 140%", "event": "COVID-19 疫情",     "note": "2020/3 底部後一年漲逾80%"},
    {"period": "2022-01~2022-10", "level": "< 150%", "event": "升息循環/俄烏戰爭", "note": "2023年台股反彈逾40%"},
    {"period": "2024-07~2024-08", "level": "< 150%", "event": "日圓急升/大盤急跌", "note": "急跌後兩週內收復失地"},
]

# 歷史高檔警戒對照表
HIGH_MARGIN_HISTORY_RECORDS = [
    {"period": "2000年",  "ratio": "極高",  "event": "網路泡沫高峰",     "outcome": "之後崩跌 80%，耗時3年才觸底"},
    {"period": "2007年",  "ratio": "過高",  "event": "金融海嘯前夕",     "outcome": "之後崩跌 60%+，金融海嘯"},
    {"period": "2026/6月","ratio": "198%",  "event": "融資維持率高峰",   "outcome": "7月暴跌 18%"},
]

def get_market_signal_data():
    now = datetime.now()
    if (_market_signal_cache["data"] is not None and
            _market_signal_cache["time"] is not None and
            (now - _market_signal_cache["time"]).total_seconds() < 1800):
        return _market_signal_cache["data"]

    result = {
        "margin_balance": None,
        "maintenance_ratio": None,
        "margin_history": [],
        "margin_changes": {"5d": None, "10d": None, "20d": None},
        "taiex_changes":  {"5d": None, "10d": None, "20d": None},
        "signal": "🟢",
        "signal_label": "正常",
        "signal_color": "#4ade80",
        "signal_sub": "維持率 150~170%，槓桿在安全區間",
        "margin_vs_taiex": [],
        "history_records": MARGIN_HISTORY_RECORDS,
        "high_history_records": HIGH_MARGIN_HISTORY_RECORDS,
        "error": None,
        "update_time": now.strftime("%Y-%m-%d %H:%M"),
    }

    # ── 1. 融資資料 (FinLab：融資今日餘額 × 收盤價，估算) ─────────
    try:
        # 其他頁面可能改過 data.date_range，這裡先設成足夠的長度
        data.date_range = ((now - timedelta(days=300)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d"))
        bal_raw = pd.DataFrame(data.get("margin_transactions:融資今日餘額"))
        cls_raw = pd.DataFrame(data.get("price:收盤價"))
        bal_df = bal_raw.iloc[-130:]
        cls_df = cls_raw.reindex(index=bal_raw.index, columns=bal_raw.columns).ffill().iloc[-130:]
        # 成本估計：近 60 日均價（融資多為近期買進）；融資成數以 60% 計
        cost_df = cls_df.rolling(60, min_periods=20).mean()
        mv_series   = (bal_df * cls_df).sum(axis=1) * 1000 / 1e8          # 融資市值(億元)
        loan_series = (bal_df * cost_df).sum(axis=1) * 1000 * 0.6 / 1e8   # 估計融資金額(億元)
        margin_series = []
        for idx in mv_series.index:
            mv = float(mv_series[idx]); ln = float(loan_series[idx])
            if mv <= 0 or ln != ln or ln <= 0:
                continue
            try:
                date_str = pd.to_datetime(idx).strftime("%Y-%m-%d")
            except Exception:
                date_str = str(idx)[:10]
            margin_series.append({
                "date": date_str, "balance": mv, "market_value": mv,
                "maintenance_ratio": round(mv / ln * 100, 1),
            })
        margin_series.sort(key=lambda x: x["date"])
        print(f"[market_signal] FinLab 融資資料 rows={len(margin_series)}")

        if margin_series:
            latest = margin_series[-1]
            result["margin_balance"] = round(latest["balance"], 1)
            result["maintenance_ratio"] = latest["maintenance_ratio"]
            for days, key in [(5, "5d"), (10, "10d"), (20, "20d")]:
                if len(margin_series) > days:
                    old = margin_series[-days - 1]["balance"]
                    new_v = margin_series[-1]["balance"]
                    if old > 0:
                        result["margin_changes"][key] = round((new_v - old) / old * 100, 2)
            result["margin_history"] = margin_series[-25:]
    except Exception as e:
        result["error"] = f"融資資料: {e}"
        print(f"[market_signal] 融資資料錯誤: {e}")

    # ── 2. 大盤 (Yahoo Finance ^TWII) ────────────────────────
    try:
        taiex_url = "https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII?interval=1d&range=3mo"
        tr = requests.get(taiex_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        tj = tr.json()
        timestamps = tj["chart"]["result"][0]["timestamp"]
        closes     = tj["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        taiex_series = sorted(
            [{"date": datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d"), "close": c}
             for ts, c in zip(timestamps, closes) if c is not None],
            key=lambda x: x["date"]
        )
        for days, key in [(5, "5d"), (10, "10d"), (20, "20d")]:
            if len(taiex_series) > days:
                old = taiex_series[-days - 1]["close"]
                new_v = taiex_series[-1]["close"]
                if old > 0:
                    result["taiex_changes"][key] = round((new_v - old) / old * 100, 2)
    except Exception as e:
        print(f"[market_signal] TAIEX資料錯誤: {e}")

    # ── 3. 融資 vs 大盤對比 ───────────────────────────────────
    comparisons = []
    for days, key, label in [(5, "5d", "近5日"), (10, "10d", "近10日"), (20, "20d", "近20日")]:
        mc = result["margin_changes"][key]
        tc = result["taiex_changes"][key]
        if mc is not None and tc is not None:
            # 融資減少幅度 > 大盤跌幅：兩者都為負，且融資下跌更深
            drop_exceeds = (mc < 0 and tc < 0 and abs(mc) > abs(tc))
            comparisons.append({
                "period": label,
                "margin_change": mc,
                "taiex_change": tc,
                "margin_drop_exceeds": drop_exceeds,
            })
    result["margin_vs_taiex"] = comparisons

    # ── 4. 燈號 ──────────────────────────────────────────────
    mr   = result["maintenance_ratio"]
    mc20 = result["margin_changes"]["20d"]
    tc20 = result["taiex_changes"]["20d"]
    drop_exceeds_20d = (mc20 is not None and tc20 is not None and
                        mc20 < 0 and tc20 < 0 and abs(mc20) > abs(tc20))

    if mr is not None and mr > 195:
        result.update({"signal": "🔴", "signal_label": "極度過熱", "signal_color": "#dc2626",
                        "signal_sub": "維持率 > 195%，歷史案例：2026/6月維持率198% → 7月暴跌18%"})
    elif mr is not None and mr > 180:
        result.update({"signal": "🟠", "signal_label": "過熱警戒", "signal_color": "#f97316",
                        "signal_sub": "維持率 180~195%，槓桿偏高，歷史上此區間後市多有修正"})
    elif mr is not None and mr > 170:
        result.update({"signal": "🟡", "signal_label": "偏高注意", "signal_color": "#fbbf24",
                        "signal_sub": "維持率 170~180%，偏高區間，留意回檔風險"})
    elif mr is not None and mr < 140 and drop_exceeds_20d:
        result.update({"signal": "💎", "signal_label": "強力買點", "signal_color": "#818cf8",
                        "signal_sub": "維持率 < 140% 且融資減少 > 大盤跌幅 → 強制斷頭潮完成，歷史強反彈訊號"})
    elif mr is not None and mr < 150:
        result.update({"signal": "💎", "signal_label": "低檔買點", "signal_color": "#818cf8",
                        "signal_sub": "維持率 < 150%，籌碼洗乾淨，歷史低點買進機會"})
    elif (mc20 is not None and tc20 is not None and
          mc20 < 0 and tc20 < 0 and abs(mc20 - tc20) < 3):
        result.update({"signal": "🟡", "signal_label": "偏高注意", "signal_color": "#fbbf24",
                        "signal_sub": "融資減少幅度接近大盤跌幅，持續追蹤"})
    else:
        result.update({"signal": "🟢", "signal_label": "正常", "signal_color": "#4ade80",
                        "signal_sub": "維持率 150~170%，槓桿在安全區間"})

    _market_signal_cache["data"] = result
    _market_signal_cache["time"] = now
    return result


def get_cached_data():
    now = datetime.now()
    if _cache["data"] is None or (now - _cache["time"]).total_seconds() > 1800:
        _cache["data"] = get_all_data()
        _cache["time"] = now
    return _cache["data"]


def get_funds_flow_data():
    """懶載入：近5日外資+投信按產業資金流向泡泡圖資料"""
    now = datetime.now()
    if _funds_flow_cache["data"] is not None and (now - _funds_flow_cache["time"]).total_seconds() < 1800:
        return _funds_flow_cache["data"]

    empty = {"industries": [], "stats": {"漲潮": 0, "輪動": 0, "觀望": 0, "退潮": 0}, "date_range": ""}

    try:
        finlab.login(api_token=FINLAB_API_KEY)
        today_dt = datetime.today()
        fetch_start = (today_dt - timedelta(days=20)).strftime("%Y-%m-%d")
        data.date_range = (fetch_start, today_dt.strftime("%Y-%m-%d"))

        # 外資 + 投信 買賣超股數
        foreign_raw = data.get("institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)")
        trust_raw   = data.get("institutional_investors_trading_summary:投信買賣超股數")

        foreign_df = pd.DataFrame(foreign_raw.values, index=pd.to_datetime(foreign_raw.index.astype(str)), columns=foreign_raw.columns)
        trust_df   = pd.DataFrame(trust_raw.values,   index=pd.to_datetime(trust_raw.index.astype(str)),   columns=trust_raw.columns)

        print(f"[funds_flow] foreign_df shape={foreign_df.shape}, index[-3:]={list(foreign_df.index[-3:])}")
        print(f"[funds_flow] trust_df   shape={trust_df.shape},   index[-3:]={list(trust_df.index[-3:])}")
        # 印出外資原始值範例（確認單位）
        sample_col = foreign_df.columns[0]
        print(f"[funds_flow] 外資樣本 [{sample_col}] 最後5日值: {foreign_df[sample_col].tail(5).to_dict()}")

        # 取最近 5 個共同交易日
        common_dates = foreign_df.index.intersection(trust_df.index).sort_values()
        use_idx = common_dates[-5:] if len(common_dates) >= 5 else common_dates
        print(f"[funds_flow] 共同交易日數={len(common_dates)}, use_idx={list(use_idx)}")
        if len(use_idx) == 0:
            _funds_flow_cache.update({"data": empty, "time": now})
            return empty

        foreign_5d = foreign_df.loc[use_idx]
        trust_5d   = trust_df.loc[use_idx]

        all_stocks = list(set(foreign_5d.columns.tolist()) | set(trust_5d.columns.tolist()))
        foreign_5d = foreign_5d.reindex(columns=all_stocks).fillna(0)
        trust_5d   = trust_5d.reindex(columns=all_stocks).fillna(0)
        net_shares_5d = foreign_5d + trust_5d
        print(f"[funds_flow] all_stocks 總數={len(all_stocks)}, net_shares_5d 非零欄數={int((net_shares_5d != 0).any().sum())}")

        # 收盤價（優先使用全域快取）
        close_df = _global_close_3m
        if close_df is None:
            print("[funds_flow] _global_close_3m 為 None，重新抓收盤價")
            close_raw = data.get("price:收盤價")
            close_df  = pd.DataFrame(close_raw.values, index=pd.to_datetime(close_raw.index.astype(str)), columns=close_raw.columns)
        else:
            print(f"[funds_flow] 使用快取 close_df shape={close_df.shape}, index[-3:]={list(close_df.index[-3:])}")

        common_stocks = [s for s in all_stocks if s in close_df.columns]
        print(f"[funds_flow] common_stocks(有收盤價的) = {len(common_stocks)} / {len(all_stocks)}")

        # 確認 use_idx 是否在 close_df.index 內
        matched_dates = [d for d in use_idx if d in close_df.index]
        print(f"[funds_flow] use_idx 能在 close_df 找到的日期數 = {len(matched_dates)} / {len(use_idx)}")

        close_5d = close_df.reindex(use_idx)[common_stocks].ffill().bfill()
        nan_count = int(close_5d.isna().sum().sum())
        print(f"[funds_flow] close_5d NaN 數={nan_count}")
        # 印出單一股票的收盤與買賣超
        if common_stocks:
            s0 = common_stocks[0]
            print(f"[funds_flow] 樣本股[{s0}] close_5d={close_5d[s0].to_dict()}")
            print(f"[funds_flow] 樣本股[{s0}] net_shares={net_shares_5d[s0].to_dict()}")

        # 每日淨資金（億元）= 買賣超股數 × 收盤價 / 1e8
        net_amount_5d = net_shares_5d[common_stocks].multiply(close_5d).fillna(0) / 1e8
        total_abs = float(net_amount_5d.abs().sum().sum())
        print(f"[funds_flow] net_amount_5d 所有產業合計絕對值={total_abs:.4f} 億元")

        # 產業分類
        industry_dict = _global_industry_dict if _global_industry_dict else {}
        print(f"[funds_flow] industry_dict 大小={len(industry_dict)}")
        stocks_with_industry = sum(1 for s in common_stocks if industry_dict.get(s))
        print(f"[funds_flow] common_stocks 中有產業分類的數量={stocks_with_industry}")

        # 按產業加總每日淨資金
        industry_daily = {}
        for stock in common_stocks:
            industry = industry_dict.get(stock, "")
            if not industry:
                continue
            flow = net_amount_5d[stock].fillna(0)
            if industry not in industry_daily:
                industry_daily[industry] = flow.copy()
            else:
                industry_daily[industry] = industry_daily[industry] + flow

        print(f"[funds_flow] 分組後產業數={len(industry_daily)}")

        # 計算每產業統計與分類
        industries = []
        skipped_tiny = 0
        for industry, flow_series in industry_daily.items():
            cumul = float(round(flow_series.sum(), 2))
            avg   = float(round(flow_series.mean(), 2))
            abs_c = abs(cumul)
            if abs_c < 0.05:
                skipped_tiny += 1
                continue

            if abs_c < 0.5:
                category = "觀望"
            elif cumul > 0 and avg > 0:
                category = "漲潮"
            elif cumul < 0 and avg < 0:
                category = "退潮"
            else:
                category = "輪動"

            industries.append({
                "industry": industry,
                "cumul":     cumul,
                "avg":       avg,
                "abs_cumul": round(abs_c, 2),
                "category":  category,
            })

        print(f"[funds_flow] 過濾後產業數={len(industries)}，因金額<0.05億被略過={skipped_tiny}")
        # 印出前10大產業
        industries_sorted_tmp = sorted(industries, key=lambda x: x["abs_cumul"], reverse=True)
        for r in industries_sorted_tmp[:10]:
            print(f"  {r['industry']:15s}  cumul={r['cumul']:8.2f}  avg={r['avg']:7.2f}  [{r['category']}]")

        industries.sort(key=lambda x: x["abs_cumul"], reverse=True)
        stats = {cat: sum(1 for r in industries if r["category"] == cat) for cat in ["漲潮", "輪動", "觀望", "退潮"]}
        date_range = f"{use_idx[0].strftime('%m/%d')} ~ {use_idx[-1].strftime('%m/%d')}"
        result = {"industries": industries, "stats": stats, "date_range": date_range}
        print(f"[funds_flow] 最終：{len(industries)} 個產業，漲潮={stats['漲潮']} 輪動={stats['輪動']} 觀望={stats['觀望']} 退潮={stats['退潮']}")

    except Exception as e:
        import traceback
        print(f"[funds_flow] 錯誤: {e}")
        traceback.print_exc()
        result = empty

    _funds_flow_cache.update({"data": result, "time": now})
    return result

@app.route("/")
def home():
    s1, s2, s3, s4, s5, s6, s7, s7b, s15 = get_cached_data()
    s16_count = len(_s16_cache["data"]) if _s16_cache["data"] is not None else 0
    s17_count = len(_s17_cache["data"]["stocks"]) if _s17_cache["data"] is not None else "點擊載入"
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    return render_template_string(HOME_TEMPLATE, counts=[len(s1), len(s3), len(s4), len(s5), len(s6), len(s7), len(s7b), len(s15), s16_count, s17_count], update_time=update_time)


# 策略七獨立快取（懶載入，只有點進去才算）
_s7_cache = {"data": None, "time": None}

def get_s7_data():
    """懶載入策略七：近兩個月處置股"""
    now = datetime.now()
    if _s7_cache["data"] is not None and (now - _s7_cache["time"]).total_seconds() < 1800:
        return _s7_cache["data"]

    s7 = []
    try:
        disposal_stocks_2m = _global_disposal_2m
        close_3m = _global_close_3m
        high_3m  = _global_high_3m

        if not disposal_stocks_2m or close_3m is None:
            return s7

        for stock_id, info in disposal_stocks_2m.items():
            try:
                if stock_id not in close_3m.columns:
                    continue
                prices = close_3m[stock_id].dropna()
                if len(prices) < 20:
                    continue

                ma10 = prices.rolling(10).mean()
                ma20 = prices.rolling(20).mean()
                hist_price = prices.iloc[-1]
                current_ma10 = ma10.iloc[-1]
                current_ma20 = ma20.iloc[-1]
                two_m_ago = pd.Timestamp(datetime.today().date()) - pd.Timedelta(days=60)
                if high_3m is not None and stock_id in high_3m.columns:
                    highs = high_3m[stock_id].dropna()
                    high_2m = highs[highs.index >= two_m_ago].max()
                else:
                    high_2m = prices[prices.index >= two_m_ago].max()

                if pd.isna(current_ma10) or pd.isna(current_ma20):
                    continue

                # 過濾20元以下
                if hist_price < 20:
                    continue

                # 處置期間（民國轉西元）
                period_raw = info.get("period", "")
                try:
                    import re as _re
                    period_ad = _re.sub(r'(\d{3})/', lambda m: str(int(m.group(1))+1911)+'/', period_raw)
                except:
                    period_ad = period_raw

                s7.append({
                    "股票代號": stock_id,
                    "股票名稱": info.get("name", ""),
                    "處置期間": period_ad,
                    "昨收": round(hist_price, 2),
                    "2月高點": round(high_2m, 2),
                    "10日均線": round(current_ma10, 2),
                    "20日均線": round(current_ma20, 2),
                    "_below_ma10": hist_price < current_ma10,
                    "_stock_id": stock_id,
                })
            except:
                continue

        s7.sort(key=lambda x: x["股票代號"])

        # 批次抓即時股價，重新計算均線
        s7_ids = [x["_stock_id"] for x in s7]
        if s7_ids:
            rt_prices = get_realtime_prices(s7_ids)
            for item in s7:
                sid = item.pop("_stock_id")
                rt = rt_prices.get(sid, {})
                rt_price = rt.get("price", None)
                item["即時股價"] = rt_price if rt_price else item["昨收"]

                if rt_price and sid in close_3m.columns:
                    try:
                        hist = close_3m[sid].dropna()
                        today_ts = pd.Timestamp(datetime.today().date())
                        if hist.index[-1] < today_ts:
                            new_row = pd.Series([rt_price], index=[today_ts])
                            prices_with_today = pd.concat([hist, new_row])
                        else:
                            prices_with_today = hist.copy()
                            prices_with_today.iloc[-1] = rt_price
                        new_ma10 = round(prices_with_today.rolling(10).mean().iloc[-1], 2)
                        new_ma20 = round(prices_with_today.rolling(20).mean().iloc[-1], 2)
                        two_m_ago = pd.Timestamp(datetime.today().date()) - pd.Timedelta(days=60)
                        if high_3m is not None and sid in high_3m.columns:
                            highs = high_3m[sid].dropna()
                            hist_high = highs[highs.index >= two_m_ago].max()
                        else:
                            hist_high = prices_with_today[prices_with_today.index >= two_m_ago].max()
                        # 和今日即時價比較取最大
                        new_high = round(max(hist_high, rt_price), 2)
                        item["10日均線"] = new_ma10
                        item["20日均線"] = new_ma20
                        item["2月高點"] = new_high
                        item["_below_ma10"] = rt_price < new_ma10
                    except Exception as e:
                        print(f"策略七重新計算均線失敗 {sid}: {e}")

        print(f"近兩個月處置股（懶載入）: {len(s7)}筆")
    except Exception as e:
        print(f"策略七懶載入錯誤: {e}")
        s7 = []

    _s7_cache["data"] = s7
    _s7_cache["time"] = now
    return s7

_s16_cache = {"data": None, "time": None}

def get_revenue_growth_data():
    """懶載入策略16：營收連續成長（連續3個月 YoY≥30% 且 MoM≥30%）"""
    now = datetime.now()
    if _s16_cache["data"] is not None and (now - _s16_cache["time"]).total_seconds() < 1800:
        return _s16_cache["data"]

    s16 = []
    try:
        finlab.login(api_token=FINLAB_API_KEY)
        today = datetime.today()
        rev_start = (today - timedelta(days=550)).strftime("%Y-%m-%d")
        data.date_range = (rev_start, today.strftime("%Y-%m-%d"))

        rev = data.get("monthly_revenue:當月營收")
        rev.index = pd.to_datetime(rev.index.astype(str))

        close_3m  = _global_close_3m
        volume_3m = _global_volume_3m
        name_dict = _global_name_dict
        industry_dict = _global_industry_dict

        for stock in rev.columns:
            if not is_valid_stock(stock):
                continue

            series = rev[stock].dropna()
            if len(series) < 14:
                continue

            all_ok = True
            yoy_list = []
            mom_list = []
            latest_month = None

            for i in range(3):
                idx = len(series) - 1 - i
                curr_date = series.index[idx]
                curr_val = series.iloc[idx]

                if curr_val <= 0 or idx < 1:
                    all_ok = False
                    break

                # MoM：與上個月比
                prev_val = series.iloc[idx - 1]
                if prev_val <= 0:
                    all_ok = False
                    break
                mom = (curr_val / prev_val) - 1

                # YoY：與去年同月比
                target_year  = curr_date.year - 1
                target_month = curr_date.month
                same_month_data = series[
                    (series.index.year == target_year) & (series.index.month == target_month)
                ]
                if len(same_month_data) == 0 or same_month_data.iloc[0] <= 0:
                    all_ok = False
                    break
                yoy = (curr_val / same_month_data.iloc[0]) - 1

                if yoy < 0.30 or mom < 0.30:
                    all_ok = False
                    break

                if i == 0:
                    latest_month = f"{curr_date.year}/{curr_date.month:02d}"

                yoy_list.append(yoy)
                mom_list.append(mom)

            if not all_ok or len(yoy_list) < 3:
                continue

            # 股價 > 20 元
            if close_3m is None or stock not in close_3m.columns:
                continue
            price_series = close_3m[stock].dropna()
            if len(price_series) == 0:
                continue
            latest_price = price_series.iloc[-1]
            if latest_price <= 20:
                continue

            # 五日均量 > 500 張
            if volume_3m is None or stock not in volume_3m.columns:
                continue
            vol = volume_3m[stock].dropna()
            if len(vol) < 5 or vol.iloc[-5:].mean() <= 500:
                continue

            s16.append({
                "股票代號": stock,
                "股票名稱": name_dict.get(stock, ""),
                "產業別": industry_dict.get(stock, ""),
                "最新月份": latest_month,
                "YoY": f"{yoy_list[0]*100:.1f}%",
                "MoM": f"{mom_list[0]*100:.1f}%",
                "目前股價": round(latest_price, 2),
            })

        s16.sort(key=lambda x: float(x["YoY"].replace("%", "")), reverse=True)
        print(f"營收連續成長: {len(s16)}筆")
    except Exception as e:
        print(f"策略十六錯誤: {e}")
        s16 = []

    _s16_cache["data"] = s16
    _s16_cache["time"] = now
    return s16


_s17_cache = {"data": None, "time": None}


def compute_weekly_3k(open_df, high_df, low_df, close_df, vol_df, today=None,
                      name_dict=None, industry_dict=None, min_price=20, min_vol_lots=500):
    """週K 3K法突破（天機圖手冊）：
    上一個完整週的週最高價 > 前2週最高價的最高者。
    回傳 (stocks, week_label)。資料皆為日線 DataFrame（index=日期, columns=股票代號）。"""
    name_dict = name_dict or {}
    industry_dict = industry_dict or {}
    today = pd.Timestamp(today or datetime.today().date())
    rule = "W-FRI"
    wo = open_df.resample(rule).first()
    wh = high_df.resample(rule).max()
    wl = low_df.resample(rule).min()
    wc = close_df.resample(rule).last()
    days = close_df.resample(rule).count()
    wv = vol_df.resample(rule).sum() / days.replace(0, float("nan")) / 1000  # 週日均量（張）
    ma60 = close_df.rolling(60, min_periods=60).mean().resample(rule).last()
    ma240 = close_df.rolling(240, min_periods=240).mean().resample(rule).last()

    # 只用「已經收完」的週：本週還沒結束就往前一週
    last_data_day = close_df.index.max()
    this_week_end = (today + pd.offsets.Week(weekday=4)) if today.weekday() != 4 else today
    week_labels = list(wc.index)
    target = week_labels[-1]
    if target >= this_week_end and not (today.weekday() == 4 and last_data_day.normalize() == today):
        target = week_labels[-2]
    ti = week_labels.index(target)
    if ti < 2:
        return [], str(target)[:10]

    # 週KD(9)，算法與日KD策略相同
    low9 = wl.rolling(9, min_periods=1).min()
    high9 = wh.rolling(9, min_periods=1).max()
    denom = (high9 - low9)
    denom[denom == 0] = float("nan")
    rsv = ((wc - low9) / denom * 100).clip(0, 100).fillna(50)
    k_w = rsv.ewm(alpha=1/3, adjust=False).mean()
    d_w = k_w.ewm(alpha=1/3, adjust=False).mean()

    prev_hi = wh.iloc[ti-2:ti].max()
    prev_lo = wl.iloc[ti-2:ti].min()
    h, l, c, o = wh.iloc[ti], wl.iloc[ti], wc.iloc[ti], wo.iloc[ti]
    c_prev = wc.iloc[ti-1]
    week_start = close_df.index[close_df.index > week_labels[ti-1]].min()
    week_last = close_df.index[close_df.index <= target].max()

    stocks = []
    for sid in wc.columns:
        try:
            if not is_valid_stock(sid):
                continue
            hv, ph, cv = h[sid], prev_hi[sid], c[sid]
            if pd.isna(hv) or pd.isna(ph) or pd.isna(cv) or not hv > ph:
                continue
            if cv <= min_price:
                continue
            vol = wv[sid].iloc[ti]
            if pd.isna(vol) or vol < min_vol_lots:
                continue
            breakout = max(ph, o[sid]) if not pd.isna(o[sid]) else ph
            chg = (cv / c_prev[sid] - 1) if c_prev[sid] and not pd.isna(c_prev[sid]) else float("nan")
            k_now, d_now = k_w[sid].iloc[ti], d_w[sid].iloc[ti]
            k_prev = k_w[sid].iloc[ti-1]
            m60, m240 = ma60[sid].iloc[ti], ma240[sid].iloc[ti]
            above60 = (not pd.isna(m60)) and cv > m60
            above240 = (not pd.isna(m240)) and cv > m240
            latest = close_df[sid].dropna()
            stocks.append({
                "股票代號": sid,
                "股票名稱": name_dict.get(sid, ""),
                "產業別": industry_dict.get(sid, ""),
                "突破價": round(float(breakout), 2),
                "週最高": round(float(hv), 2),
                "週收盤": round(float(cv), 2),
                "收盤站穩突破價": "是" if cv >= ph else "否",
                "週漲幅": f"{chg*100:.1f}%" if chg == chg else "-",
                "週K": round(float(k_now), 1),
                "週D": round(float(d_now), 1),
                "前週K<50": "是" if k_prev < 50 else "否",
                "站上季線": "是" if above60 else ("資料不足" if pd.isna(m60) else "否"),
                "站上年線": "是" if above240 else ("資料不足" if pd.isna(m240) else "否"),
                "前2週最低（跌破出場）": round(float(prev_lo[sid]), 2),
                "週日均量(張)": int(round(float(vol))),
                "最新收盤": round(float(latest.iloc[-1]), 2) if len(latest) else "-",
                "_score": int(bool(k_prev < 50)) + int(bool(above60)) + int(bool(above240)),
                "_chg": float(chg) if chg == chg else -9.0,
            })
        except Exception:
            continue

    # 手冊條件越多越前面：前週KD<50、站上季線、站上年線；同分依週漲幅
    stocks.sort(key=lambda x: (-x["_score"], -x["_chg"]))
    for x in stocks:
        x.pop("_score", None); x.pop("_chg", None)
    period = f"{week_start.strftime('%Y/%m/%d')}~{week_last.strftime('%m/%d')}" if pd.notna(week_start) else str(target)[:10]
    return stocks, period


def get_weekly_3k_data():
    """懶載入策略17：週K 3K突破"""
    now = datetime.now()
    if _s17_cache["data"] is not None and (now - _s17_cache["time"]).total_seconds() < 1800:
        return _s17_cache["data"]
    result = {"stocks": [], "period": ""}
    try:
        finlab.login(api_token=FINLAB_API_KEY)
        today = datetime.today()
        start = (today - timedelta(days=420)).strftime("%Y-%m-%d")
        data.date_range = (start, today.strftime("%Y-%m-%d"))

        def to_df(x):
            return pd.DataFrame(x.values, index=pd.to_datetime(x.index.astype(str)), columns=x.columns)

        o = to_df(data.get("price:開盤價"))
        h = to_df(data.get("price:最高價"))
        l = to_df(data.get("price:最低價"))
        c = to_df(data.get("price:收盤價"))
        v = to_df(data.get("price:成交股數"))
        cols = [s for s in c.columns if s in o.columns and s in h.columns and s in l.columns and s in v.columns]
        stocks, period = compute_weekly_3k(o[cols], h[cols], l[cols], c[cols], v[cols], today=today.date(),
                                           name_dict=_global_name_dict, industry_dict=_global_industry_dict)
        result = {"stocks": stocks, "period": period}
        print(f"週K 3K突破（{period}）: {len(stocks)}筆")
    except Exception as e:
        import traceback
        print(f"策略十七錯誤: {e}")
        traceback.print_exc()
    _s17_cache["data"] = result
    _s17_cache["time"] = now
    return result


@app.route("/strategy/<int:sid>")
def strategy(sid):
    s1, s2, s3, s4, s5, s6, s7, s7b, s15 = get_cached_data()
    update_time = _cache["time"].strftime("%Y-%m-%d %H:%M") if _cache["time"] else datetime.now().strftime("%Y-%m-%d %H:%M")

    strategies = {
        1: {"title": "二手紅盤", "icon": "🔥", "desc": "最近一個月內，連續兩個交易日漲停的股票，依日期由新到舊排列",
            "stocks": s1, "columns": ["股票代號", "股票名稱", "產業別", "第一天漲停日", "第二天漲停日", "第一天收盤", "第二天收盤", "目前收盤價"]},
        3: {"title": "強勢股回檔", "icon": "📉", "desc": "最近3個月內任意5日漲幅≥30%，且目前從高點修正≥20%，修正最多的在前",
            "stocks": s3, "columns": ["股票代號", "股票名稱", "5日最大漲幅", "漲幅起始日", "漲幅結束日", "當時最高價", "目前股價", "從高點修正"]},
        4: {"title": "三手紅盤", "icon": "🀄", "desc": "最近一個月內，連續三天漲停 或 連續三天累積漲幅≥30%，依日期由新到舊排列",
            "stocks": s4, "columns": ["股票代號", "股票名稱", "產業別", "觸發條件", "第一天", "第二天", "第三天", "第一天收盤", "第二天收盤", "第三天收盤", "三日累積漲幅", "目前收盤價"]},
        5: {"title": "四手紅盤", "icon": "🎰", "desc": "最近一個月內，連續四天漲停 或 連續四天累積漲幅≥40%，依日期由新到舊排列",
            "stocks": s5, "columns": ["股票代號", "股票名稱", "產業別", "觸發條件", "第一天", "第二天", "第三天", "第四天", "第一天收盤", "第四天收盤", "四日累積漲幅", "目前收盤價"]},
        6: {"title": "五手紅盤", "icon": "🔴", "desc": "最近一個月內，連續五天累積漲幅≥50%，依日期由新到舊排列",
            "stocks": s6, "columns": ["股票代號", "股票名稱", "產業別", "第一天", "第五天", "第一天收盤", "第五天收盤", "五日累積漲幅", "目前收盤價"]},
        7: None,  # 懶載入，下方單獨處理
        14: {"title": "處置股", "icon": "📅", "desc": "目前正在被處置的股票，最快出關的在前",
            "stocks": s7b, "columns": ["股票代號", "股票名稱", "處置期間", "出關日", "處置第幾天", "即時股價", "昨收", "處置前高點", "處置期間最低", "回檔率", "10日均線", "20日均線"],
            "below_ma10_ids": {x["股票代號"] for x in s7b if x.get("_below_ma10")}},
        15: None,  # KD 高檔鈍化，下方單獨處理
    }

    if sid == 16:
        s16 = get_revenue_growth_data()
        s = {
            "title": "營收連續成長", "icon": "💹",
            "desc": "連續3個月 YoY≥30% 且 MoM≥30%，股價>20元，五日均量>500張，依最新YoY由高到低排列",
            "stocks": s16,
            "columns": ["股票代號", "股票名稱", "產業別", "最新月份", "YoY", "MoM", "目前股價"],
        }
        s.setdefault("below_ma10_ids", set())
        return render_template_string(DETAIL_TEMPLATE, update_time=update_time, **s)

    if sid == 17:
        s17 = get_weekly_3k_data()
        s = {
            "title": "週K 3K突破", "icon": "🗓️",
            "desc": f"週K區間 {s17['period']}｜週最高價突破前2週最高價（天機圖3K法），股價>20元、週日均量≥500張｜"
                    "排序：前週K<50、站上季線、站上年線符合越多越前面；跌破「前2週最低」為週3K賣出訊號",
            "stocks": s17["stocks"],
            "columns": ["股票代號", "股票名稱", "產業別", "突破價", "週最高", "週收盤", "收盤站穩突破價", "週漲幅",
                        "週K", "週D", "前週K<50", "站上季線", "站上年線", "前2週最低（跌破出場）", "週日均量(張)", "最新收盤"],
        }
        s.setdefault("below_ma10_ids", set())
        return render_template_string(DETAIL_TEMPLATE, update_time=update_time, **s)

    if sid not in strategies:
        return "找不到此策略", 404

    if sid == 7:
        s7_lazy = get_s7_data()
        s = {
            "title": "近兩個月處置股", "icon": "⚠️",
            "desc": "近兩個月曾被處置的股票，顯示即時股價、兩個月高點、10日線、20日線，紅底為跌破10日線",
            "stocks": s7_lazy,
            "columns": ["股票代號", "股票名稱", "處置期間", "即時股價", "昨收", "2月高點", "10日均線", "20日均線"],
            "below_ma10_ids": {x["股票代號"] for x in s7_lazy if x.get("_below_ma10")},
        }
        s.setdefault('below_ma10_ids', set())
        return render_template_string(DETAIL_TEMPLATE, update_time=update_time, **s)
    elif sid == 15:
        cols = ["股票代號", "股票名稱", "產業別", "目前K值", "目前D值", "連續天數", "今日收盤價"]
        s15_first = [x for x in s15 if x["類型"] == "初次鈍化"]
        s15_cont  = [x for x in s15 if x["類型"] == "持續鈍化"]
        return render_template_string(
            KD_DETAIL_TEMPLATE,
            update_time=update_time,
            title="KD高檔鈍化",
            icon="📈",
            desc="K值連續≥80，股價>20元，五日均量>500張｜初次鈍化=第3天，持續鈍化=第4天以上",
            columns=cols,
            first_stocks=s15_first,
            cont_stocks=s15_cont,
        )
    else:
        s = strategies[sid]
        s.setdefault('below_ma10_ids', set())
        return render_template_string(DETAIL_TEMPLATE, update_time=update_time, **s)

@app.route("/funds_flow")
def funds_flow():
    import json as _json
    # 強制清快取以觸發重新計算（debug 用）
    _funds_flow_cache.update({"data": None, "time": None})
    flow_data   = get_funds_flow_data()
    industries  = flow_data["industries"]

    # 若真實資料為空，改用假資料讓圖表可見（確認前端正常）
    if not industries:
        print("[funds_flow] 真實資料為空，改用假資料 (DEMO)")
        industries = [
            {"industry": "半導體",    "cumul":  25.3,  "avg":  5.06, "abs_cumul": 25.3,  "category": "漲潮"},
            {"industry": "電腦及週邊", "cumul":  12.1,  "avg":  2.42, "abs_cumul": 12.1,  "category": "漲潮"},
            {"industry": "光電",       "cumul":  -8.5,  "avg": -1.70, "abs_cumul":  8.5,  "category": "退潮"},
            {"industry": "金融",       "cumul":   3.2,  "avg": -0.64, "abs_cumul":  3.2,  "category": "輪動"},
            {"industry": "生技醫療",   "cumul":  -2.1,  "avg":  0.42, "abs_cumul":  2.1,  "category": "輪動"},
            {"industry": "航運",       "cumul":   0.3,  "avg":  0.06, "abs_cumul":  0.3,  "category": "觀望"},
            {"industry": "鋼鐵",       "cumul":  -5.8,  "avg": -1.16, "abs_cumul":  5.8,  "category": "退潮"},
            {"industry": "通訊網路",   "cumul":   7.4,  "avg":  1.48, "abs_cumul":  7.4,  "category": "漲潮"},
        ]
        date_range = "DEMO（真實資料暫無）"
        stats = {cat: sum(1 for r in industries if r["category"] == cat) for cat in ["漲潮", "輪動", "觀望", "退潮"]}
    else:
        date_range = flow_data["date_range"]
        stats      = flow_data["stats"]

    industries_json = _json.dumps(industries, ensure_ascii=False)
    print(f"[funds_flow] 傳到前端 industries_json 前100字元: {industries_json[:100]}")

    update_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    return render_template_string(
        FUNDS_FLOW_TEMPLATE,
        date_range=date_range,
        stats=stats,
        industries_json=industries_json,
        update_time=update_time,
    )


@app.route("/market_signal")
def market_signal():
    d = get_market_signal_data()
    return render_template_string(
        MARKET_SIGNAL_TEMPLATE,
        signal=d["signal"],
        signal_label=d["signal_label"],
        signal_color=d["signal_color"],
        signal_sub=d["signal_sub"],
        margin_balance=d["margin_balance"],
        maintenance_ratio=d["maintenance_ratio"],
        margin_changes=d["margin_changes"],
        taiex_changes=d["taiex_changes"],
        margin_vs_taiex=d["margin_vs_taiex"],
        history_records=d["history_records"],
        high_history_records=d["high_history_records"],
        error=d["error"],
        update_time=d["update_time"],
    )


TELEGRAM_TOKEN = "8721511256:AAFVhKoVQgfu43288ivwVaLxgoIVNFRtXKs"
TELEGRAM_CHAT_ID = "7449081850"

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        print(f"Telegram 發送失敗: {e}")

_notified_today = {}  # {股票代號: 日期} 防止重複通知

def check_and_notify_s7():
    """每5分鐘檢查策略7：即時股價 <= 2月高點 * 0.82 就發 Telegram（每天每檔只通知一次）"""
    global _notified_today
    today_str = date.today().strftime("%Y-%m-%d")
    _notified_today = {k: v for k, v in _notified_today.items() if v == today_str}

    now = datetime.now()
    if not (9 <= now.hour < 13 or (now.hour == 13 and now.minute <= 35)):
        return

    try:
        s7 = get_s7_data()
        alerts = []
        for stock in s7:
            sid = stock["股票代號"]
            if _notified_today.get(sid) == today_str:
                continue
            price = stock.get("即時股價", 0)
            high = stock.get("2月高點", 0)
            if high > 0 and price > 0 and price <= high * 0.82:
                drop_pct = (price - high) / high * 100
                name = stock["股票名稱"]
                ma10 = stock.get("10日均線", "-")
                ma20 = stock.get("20日均線", "-")
                # 判斷是否還在處置中（用 disposal_stocks_2m 判斷）
                is_active = sid in _global_disposal_2m
                status = "🔴 處置中" if is_active else "⚪ 已結束"
                line = f"{status} <b>{sid} {name}</b>\n即時價: {price} | 2月高點: {high} | 跌幅: {drop_pct:.1f}%\n10日線: {ma10} | 20日線: {ma20}"
                alerts.append(line)
                _notified_today[sid] = today_str
        if alerts:
            msg = "\U0001F4C9 <b>處置股跌破高點82%警示</b>\n\n" + "\n\n".join(alerts)
            send_telegram(msg)
            print(f"[Telegram] 發送 {len(alerts)} 筆警示")
    except Exception as e:
        print(f"check_and_notify_s7 錯誤: {e}")

# 啟動排程器
scheduler = BackgroundScheduler(timezone="Asia/Taipei")
scheduler.add_job(lambda: (_cache.update({"data": None, "time": None}), _s7_cache.update({"data": None, "time": None}), _s16_cache.update({"data": None, "time": None}), _s17_cache.update({"data": None, "time": None}), _funds_flow_cache.update({"data": None, "time": None}), _market_signal_cache.update({"data": None, "time": None})), "cron", hour=15, minute=0)
scheduler.add_job(check_and_notify_s7, "interval", minutes=5)
scheduler.start()

if __name__ == "__main__":
    port = 5000
    print(f"Starting server at http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=True)
