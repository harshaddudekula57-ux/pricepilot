from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os, json, requests
from datetime import datetime

app = FastAPI()
CONFIG_FILE = "config.json"

DISTRICT_SHOWTIMES = "yugenox~district-movie-showtimes"
DISTRICT_MOVIES = "yugenox~district-movies"
BMS_SCRAPER = "silentflow~bookmyshow-scraper"
APIFY_BASE = "https://api.apify.com/v2"

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            return json.load(open(CONFIG_FILE, "r", encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_config(data):
    json.dump(data, open(CONFIG_FILE, "w", encoding="utf-8"), indent=2)

def get_token():
    cfg = load_config()
    return cfg.get("apify_token") or os.environ.get("APIFY_API_TOKEN", "")

def format_time(dt_str):
    if not dt_str or dt_str == "TBA":
        return "TBA"
    try:
        dt = datetime.fromisoformat(str(dt_str).replace("Z", "+00:00"))
        return dt.strftime("%I:%M %p")
    except Exception:
        return str(dt_str)

class Query(BaseModel):
    movie: str
    city: str

class Keys(BaseModel):
    apify_token: str = ""

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PricePilot</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:Segoe UI,sans-serif}
body{background:#0b0714;color:#fff;display:flex;min-height:100vh}
.sidebar{width:240px;background:#120b24;padding:20px;border-right:1px solid #2a1b4e;display:flex;flex-direction:column;justify-content:space-between}
.logo{font-size:22px;font-weight:bold;margin-bottom:30px}.logo span{color:#a855f7}
.nav-item{padding:12px;border-radius:8px;margin-bottom:10px;color:#9ca3af;cursor:pointer}
.nav-item.active{background:#3b1d7a;color:#fff;border:1px solid #a855f7}
.main{flex:1;padding:30px;background:radial-gradient(circle at top right,#2e1065,#0b0714 50%)}
.hero h1{font-size:42px;margin-bottom:10px}.hero h1 span{color:#a855f7}
.hero p{color:#9ca3af;margin-bottom:20px}
.search-container{display:flex;gap:10px;background:#160d2b;padding:8px;border-radius:12px;border:1px solid #3b1d7a;margin-bottom:30px;flex-wrap:wrap}
.search-container input{flex:1;min-width:180px;background:transparent;border:none;color:#fff;padding:12px;font-size:16px;outline:none}
.search-btn{background:#7e22ce;color:#fff;border:none;padding:12px 25px;border-radius:8px;font-weight:bold;cursor:pointer}
.city-select{background:#1e113b;color:#fff;border:1px solid #3b1d7a;border-radius:8px;padding:0 15px;height:44px}
.geo-btn{background:#1e113b;color:#a855f7;border:1px solid #a855f7;border-radius:8px;padding:12px 15px;cursor:pointer;font-size:14px}
.comp-box{background:#120b24;border-radius:16px;padding:20px;border:1px solid #2a1b4e;margin-bottom:20px;overflow-x:auto}
.live-badge{background:#052e16;color:#4ade80;border:1px solid #166534;padding:5px 12px;border-radius:20px;font-size:12px;float:right}
table{width:100%;border-collapse:collapse;margin-top:15px;min-width:920px}
th{text-align:left;color:#9ca3af;font-size:12px;padding:10px;border-bottom:1px solid #2a1b4e;white-space:nowrap}
td{padding:15px 10px;border-bottom:1px solid #1e113b;vertical-align:middle}
.cheapest-row{background:#062c22;border:1px solid #10b981}
.cheapest-badge{background:#10b981;color:#000;padding:4px 10px;border-radius:20px;font-weight:bold;font-size:12px;white-space:nowrap}
.row-book-btn{background:#4ade80;color:#000;border:none;padding:8px 14px;border-radius:6px;font-weight:bold;cursor:pointer;font-size:13px;white-space:nowrap}
.row-book-btn:hover{background:#22c55e}
.best-deal{background:#062c22;border:1px solid #10b981;border-radius:12px;padding:15px 20px;display:none;justify-content:space-between;align-items:center;margin-bottom:20px;flex-wrap:wrap;gap:10px}
.best-deal h3{color:#4ade80}
.book-btn{background:#4ade80;color:#000;border:none;padding:12px 20px;border-radius:8px;font-weight:bold;cursor:pointer}
.keys-box{background:#120b24;border:1px solid #3b1d7a;border-radius:16px;padding:20px;margin-bottom:20px}
.keys-box h3{color:#a855f7;margin-bottom:15px}
.keys-box label{display:block;font-size:12px;color:#9ca3af;margin:10px 0 5px}
.keys-box input{width:100%;background:#1e113b;border:1px solid #3b1d7a;color:#fff;padding:10px;border-radius:8px;font-size:14px}
.keys-btns{display:flex;gap:12px;margin-top:15px;flex-wrap:wrap}
.keys-btn{background:#7e22ce;color:#fff;border:none;padding:12px 25px;border-radius:8px;font-weight:bold;cursor:pointer}
.test-btn{background:#1e113b;color:#a855f7;border:1px solid #a855f7;padding:12px 25px;border-radius:8px;font-weight:bold;cursor:pointer}
.keys-status{margin-top:10px;font-size:13px;color:#4ade80}
.error-box{background:#450a0a;border:1px solid #ef4444;color:#fca5a5;padding:15px;border-radius:12px;text-align:center;font-weight:bold;margin-top:15px;display:none}
.modal-overlay{position:fixed;inset:0;background:rgba(0,0,0,0.75);display:none;justify-content:center;align-items:center;z-index:999;padding:15px}
.modal{background:#120b24;border:1px solid #a855f7;border-radius:16px;padding:25px;max-width:460px;width:100%;text-align:center}
.modal h3{color:#a855f7;margin-bottom:12px;font-size:18px}
.modal p{color:#d1d5db;font-size:14px;line-height:1.5;margin-bottom:20px}
.modal-btns{display:flex;gap:12px;justify-content:center}
.modal-btn{padding:10px 20px;border-radius:8px;font-weight:bold;cursor:pointer;border:none;font-size:14px}
.cancel-btn{background:#374151;color:#fff}
.confirm-btn{background:#4ade80;color:#000}
.banner-box{background:#120b24;border:1px solid #2a1b4e;border-radius:16px;padding:20px;margin-bottom:20px;display:none;align-items:center;gap:20px;flex-wrap:wrap}
.banner-poster{width:120px;height:180px;border-radius:12px;object-fit:cover;background:#1e113b}
.banner-info h2{color:#a855f7;margin-bottom:8px}
.banner-info p{color:#9ca3af;font-size:14px}
.fallback-note{color:#facc15;font-size:12px;margin-top:4px}
@media(max-width:768px){
  body{flex-direction:column}
  .sidebar{width:100%;flex-direction:row;padding:12px;border-right:none;border-bottom:1px solid #2a1b4e;justify-content:space-between;align-items:center}
  .logo{margin-bottom:0;font-size:18px}
  .nav-item{display:none}
  .main{padding:15px}
  .hero h1{font-size:28px}
  .search-container{flex-direction:column}
  .search-container input{width:100%}
  .city-select{width:100%}
  .geo-btn{width:100%}
  .search-btn{width:100%}
  .best-deal{flex-direction:column;text-align:center}
  .banner-box{flex-direction:column;text-align:center}
}
</style>
</head>
<body>
<div class="sidebar">
<div>
<div class="logo">🎬 Price<span>Pilot</span></div>
<div class="nav-item active">🏠 Home</div>
<div class="nav-item" onclick="document.getElementById('keysBox').scrollIntoView({behavior:'smooth'})">⚙️ API Keys</div>
</div>
</div>
<div class="main">
<div class="hero">
<h1>Find the <span>Cheapest</span> Theater Rate!</h1>
<p>Real showtimes, exact addresses, and poster banner. Set your Apify token below and test it.</p>
</div>

<div class="keys-box" id="keysBox">
<h3>⚙️ Set Your Apify API Token</h3>
<label>Apify API Token</label>
<input type="password" id="apifyKey" placeholder="apify_api_...">
<div class="keys-btns">
  <button class="keys-btn" onclick="saveKeys()">💾 Save Token</button>
  <button class="test-btn" onclick="testApi()">🧪 Test API</button>
</div>
<div class="keys-status" id="keysStatus"></div>
</div>

<div class="search-container">
<input type="text" id="movieInput" placeholder="Enter movie name (e.g. Dada)...">
<select class="city-select" id="citySelect">
<option value="Guntur">Guntur</option>
<option value="Hyderabad">Hyderabad</option>
<option value="Bengaluru">Bengaluru</option>
<option value="Mumbai">Mumbai</option>
<option value="Delhi">Delhi</option>
<option value="Chennai">Chennai</option>
<option value="Vijayawada">Vijayawada</option>
</select>
<button class="geo-btn" onclick="useMyLocation()">📍 Use My Location</button>
<button class="search-btn" onclick="searchMovie()">🚀 Search</button>
</div>

<div class="banner-box" id="bannerBox">
  <img id="bannerPoster" class="banner-poster" src="" alt="Movie Poster">
  <div class="banner-info">
    <h2 id="bannerTitle"></h2>
    <p id="bannerSub"></p>
  </div>
</div>

<div class="comp-box">
<h3 id="tableTitle">🎟️ Real-Time Theater Comparison</h3><div class="live-badge">● Live District Data</div>
<div class="error-box" id="errorBox">Movie Not Available</div>
<table>
<thead>
<tr><th>Theater</th><th>Exact Address</th><th>Showtime</th><th>Ticket Price</th><th>Total Price</th><th>Status</th><th>Action</th></tr>
</thead>
<tbody id="resultsBody"><tr><td colspan="7" style="text-align:center;color:#9ca3af;">Set your Apify token above, test it, then search a movie.</td></tr></tbody>
</table>
</div>

<div class="best-deal" id="bestDealBox">
<div><h3 id="bestDealTitle"></h3><p id="bestDealSub"></p></div>
<button class="book-btn" onclick="bookCheapest()">Book Cheapest →</button>
</div>
</div>

<div class="modal-overlay" id="permissionModal">
  <div class="modal">
    <h3>🔐 Permission Required</h3>
    <p id="modalText"></p>
    <div class="modal-btns">
      <button class="modal-btn cancel-btn" onclick="closeModal()">Cancel</button>
      <button class="modal-btn confirm-btn" onclick="confirmRedirect()">Yes, Open Booking Page</button>
    </div>
  </div>
</div>

<script>
let pendingUrl="";

async function saveKeys(){
  const payload={ apify_token:document.getElementById('apifyKey').value.trim() };
  const res=await fetch('/save-keys',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const data=await res.json();
  document.getElementById('keysStatus').innerText=data.message;
}

async function testApi(){
  const status=document.getElementById('keysStatus');
  status.style.color="#facc15";
  status.innerText="⏳ Testing API token...";
  try{
    const res=await fetch('/test-api',{method:'POST'});
    const data=await res.json();
    if(data.success){
      status.style.color="#4ade80";
      status.innerText="✅ "+data.message;
    }else{
      status.style.color="#ef4444";
      status.innerText="❌ "+data.message;
    }
  }catch(e){
    status.style.color="#ef4444";
    status.innerText="❌ Test failed: "+e.message;
  }
}

function useMyLocation(){
  if(!navigator.geolocation){ alert("Geolocation not supported"); return; }
  navigator.geolocation.getCurrentPosition(async pos=>{
    const lat=pos.coords.latitude, lng=pos.coords.longitude;
    try{
      const res=await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`);
      const data=await res.json();
      const city = data.address.city || data.address.town || data.address.state_district || data.address.state || "";
      if(city){
        const sel=document.getElementById('citySelect');
        let found=false;
        for(let i=0;i<sel.options.length;i++){
          if(sel.options[i].value.toLowerCase()===city.toLowerCase()){ sel.selectedIndex=i; found=true; break; }
        }
        if(!found){
          const opt=document.createElement('option');
          opt.value=city; opt.text=city;
          sel.add(opt); sel.value=city;
        }
        alert("📍 Location detected: "+city);
      } else {
        alert("Could not detect city name. Please select manually.");
      }
    }catch(e){ alert("Location lookup failed. Please select city manually."); }
  }, ()=>{ alert("Location permission denied."); });
}

async function searchMovie(){
  const movie=document.getElementById('movieInput').value.trim();
  const city=document.getElementById('citySelect').value;
  if(!movie){alert("Enter movie name");return;}
  document.getElementById('tableTitle').innerText="🎟️ Real-Time Comparison – "+movie;
  document.getElementById('resultsBody').innerHTML="<tr><td colspan=7 style=text-align:center>⏳ Fetching real showtimes from District...</td></tr>";
  document.getElementById('bestDealBox').style.display="none";
  document.getElementById('errorBox').style.display="none";
  document.getElementById('bannerBox').style.display="none";
  try{
    const res=await fetch('/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({movie,city})});
    const data=await res.json();
    if(!res.ok || !data.available){ showError(data.detail || "Movie Not Available"); return; }
    render(data);
  }catch(e){ showError("Failed to fetch data. Try again."); }
}

function showError(msg){
  const err=document.getElementById('errorBox');
  err.innerText="❌ "+msg;
  err.style.display="block";
  document.getElementById('resultsBody').innerHTML="";
}

function render(data){
  if(data.banner){
    document.getElementById('bannerPoster').src=data.banner.poster || 'https://via.placeholder.com/120x180/120b24/a855f7?text='+encodeURIComponent(data.banner.title);
    document.getElementById('bannerTitle').innerText=data.banner.title || '';
    document.getElementById('bannerSub').innerText=data.banner.subtitle || '';
    document.getElementById('bannerBox').style.display="flex";
  }

  const tbody=document.getElementById('resultsBody');tbody.innerHTML="";
  data.theaters.forEach((t,i)=>{
    const isC=i===0;
    const fallbackNote = t.used_fallback ? '<div class="fallback-note">↪ BookMyShow fallback</div>' : '';
    const bookBtn = `<button class="row-book-btn" onclick="askPermission('${t.booking_url.replace(/'/g,"\\'")}','${t.name.replace(/'/g,"\\'")}','${t.showtime.replace(/'/g,"\\'")}','${t.address.replace(/'/g,"\\'")}',${t.used_fallback})">Book Now →</button>`;
    tbody.innerHTML+="<tr class='"+(isC?'cheapest-row':'')+"'><td><strong>"+t.name+"</strong></td><td>📍 "+t.address+fallbackNote+"</td><td>🕒 "+t.showtime+"</td><td>₹"+t.ticket_price+"</td><td><strong>₹"+t.total_price+"</strong></td><td>"+(isC?'<span class="cheapest-badge">👑 Cheapest!</span>':'—')+"</td><td>"+bookBtn+"</td></tr>";
  });
  const b=data.theaters[0];
  document.getElementById('bestDealTitle').innerText="👑 Best Deal: "+b.name+" – ₹"+b.total_price+" at "+b.showtime;
  document.getElementById('bestDealSub').innerText="📍 "+b.address+" | Save ₹"+data.savings+" compared to other theaters!";
  document.getElementById('bestDealBox').style.display="flex";
}

function askPermission(url,theater,time,address,usedFallback){
  pendingUrl=url;
  const platform = usedFallback ? "BookMyShow" : "the official booking platform";
  document.getElementById('modalText').innerText =
    "PricePilot cannot process payments. Do you want me to open " + platform + " for " +
    theater + " (" + address + ") at " + time + " so you can complete your payment there?";
  document.getElementById('permissionModal').style.display="flex";
}

function bookCheapest(){
  const b=document.querySelector('.cheapest-row');
  if(b){
    const btn=b.querySelector('.row-book-btn');
    if(btn) btn.click();
  }
}

function closeModal(){ document.getElementById('permissionModal').style.display="none"; }
function confirmRedirect(){
  closeModal();
  if(pendingUrl) window.open(pendingUrl, "_blank");
  else alert("No booking URL available.");
}
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def root():
    return HTML_PAGE

@app.post("/save-keys")
def save_keys(k: Keys):
    save_config(k.dict())
    return {"message": "✅ Token saved. Click Test API to verify."}

@app.post("/test-api")
def test_api():
    token = get_token()
    if not token:
        return {"success": False, "message": "No token set."}
    try:
        r = requests.get(f"{APIFY_BASE}/users/me", headers={"Authorization": f"Bearer {token}"}, timeout=15)
        if r.status_code in (200, 201):
            user = r.json().get("data", {}).get("username", "unknown")
            return {"success": True, "message": f"Token valid! Logged in as {user}"}
        return {"success": False, "message": f"Apify returned {r.status_code}"}
    except Exception as e:
        return {"success": False, "message": f"Network error: {str(e)}"}

def fetch_bms_booking_url(token, movie_title, city):
    """Use BookMyShow Scraper to get the actual movie page URL."""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "cities": [city.lower()],
        "categories": ["movies"],
        "showtimeDays": 1,
        "maxItems": 50
    }
    try:
        resp = requests.post(
            f"{APIFY_BASE}/acts/{BMS_SCRAPER}/run-sync-get-dataset-items",
            json=payload, headers=headers, timeout=120
        )
        if resp.status_code not in (200, 201):
            return None
        items = resp.json()
        if not items:
            return None
        movie_lower = movie_title.lower()
        for item in items:
            title = (item.get("title") or "").lower()
            if movie_lower in title or title in movie_lower:
                url = item.get("url") or ""
                if url and "bookmyshow.com" in url:
                    return url
        return None
    except Exception:
        return None

@app.post("/compare")
def compare(q: Query):
    token = get_token()
    if not token:
        raise HTTPException(status_code=400, detail="No Apify token set.")

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    bms_fallback = f"https://in.bookmyshow.com/explore/movies-{q.city.lower().replace(' ', '-')}"

    payload = {
        "cities": [q.city.lower()],
        "daysAhead": 1,
        "includeSeatClasses": True,
        "maxItems": 200
    }

    try:
        resp = requests.post(
            f"{APIFY_BASE}/acts/{DISTRICT_SHOWTIMES}/run-sync-get-dataset-items",
            json=payload, headers=headers, timeout=120
        )
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Apify Actor timed out.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Apify request failed: {str(e)}")

    if resp.status_code not in (200, 201):
        raise HTTPException(status_code=resp.status_code, detail=f"Apify error: {resp.text[:200]}")

    items = resp.json()
    if not items:
        raise HTTPException(status_code=404, detail=f"No showtimes in {q.city}.")

    movie_lower = q.movie.lower()
    by_movie = {}
    for item in items:
        if item.get("type") and item.get("type") != "showtime":
            continue
        title = item.get("movieName") or item.get("movie_title") or ""
        if not title:
            continue
        key = title.lower()
        by_movie.setdefault(key, {"title": title, "shows": []})
        by_movie[key]["shows"].append(item)

    matched_key = None
    for key in by_movie:
        if movie_lower in key or key in movie_lower:
            matched_key = key
            break

    if not matched_key:
        available = ", ".join(m["title"] for m in by_movie.values())
        raise HTTPException(
            status_code=404,
            detail=f"'{q.movie}' not showing in {q.city}. Currently showing: {available}"
        )

    matched = by_movie[matched_key]
    theaters = []
    for item in matched["shows"]:
        cinema_name = item.get("cinemaName") or item.get("cinema_name") or item.get("theatreName") or item.get("venueName") or ""
        min_price = item.get("minPrice") or item.get("min_price") or item.get("price") or 0
        show_time = format_time(item.get("showDateTimeIST") or item.get("show_datetime_ist") or item.get("showTime") or "TBA")
        distance = item.get("distanceKm") or item.get("distance_km") or ""
        raw_address = item.get("cinemaAddress") or item.get("cinema_address") or item.get("location") or item.get("address") or ""

        if not cinema_name or not min_price:
            continue

        try:
            price_num = int(float(str(min_price).replace("₹", "").replace(",", "").strip()))
        except:
            continue
        if price_num <= 0:
            continue

        used_fallback = False
        address = raw_address.strip() if raw_address else ""
        if not address:
            address = f"{q.city} (exact address not available on District)"
            used_fallback = True

        booking_url = item.get("bookingUrl") or item.get("booking_url")
        if not booking_url:
            booking_url = bms_fallback
            used_fallback = True

        fee = 20
        full_address = address
        if distance:
            full_address += f" · {distance} km"

        theaters.append({
            "name": cinema_name,
            "address": full_address,
            "showtime": show_time,
            "ticket_price": price_num,
            "convenience_fee": fee,
            "total_price": price_num + fee,
            "booking_url": booking_url,
            "used_fallback": used_fallback
        })

    if not theaters:
        raise HTTPException(status_code=404, detail=f"No valid showtimes for '{matched['title']}' in {q.city}.")

    theaters.sort(key=lambda x: x["total_price"])
    savings = theaters[-1]["total_price"] - theaters[0]["total_price"]

    # Fetch movie poster from District Movies Actor
    poster_url = ""
    try:
        movies_input = {"mode": "nowShowing", "cities": [q.city.lower()], "includeDetails": True}
        mresp = requests.post(
            f"{APIFY_BASE}/acts/{DISTRICT_MOVIES}/run-sync-get-dataset-items",
            json=movies_input, headers=headers, timeout=60
        )
        if mresp.status_code in (200, 201):
            for m in mresp.json():
                mname = m.get("name") or m.get("movieName") or ""
                if mname and (movie_lower in mname.lower() or mname.lower() in movie_lower):
                    poster_url = m.get("posterUrl") or m.get("poster") or m.get("image") or ""
                    break
    except Exception:
        pass

    # Fetch real BookMyShow booking URL if any theater is using fallback
    bms_real_url = None
    if any(t["used_fallback"] for t in theaters):
        bms_real_url = fetch_bms_booking_url(token, matched["title"], q.city)
        if bms_real_url:
            for t in theaters:
                if t["used_fallback"]:
                    t["booking_url"] = bms_real_url

    return {
        "available": True,
        "theaters": theaters,
        "savings": savings,
        "corrected_movie": matched["title"],
        "banner": {
            "poster": poster_url,
            "title": matched["title"],
            "subtitle": f"Cheapest: ₹{theaters[0]['total_price']} at {theaters[0]['name']} · {theaters[0]['showtime']}"
        }
    }
