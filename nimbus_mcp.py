from typing import Optional, Dict, Any
import httpx
import asyncio
from mcp.server.fastmcp import FastMCP
import os
from datetime import datetime, timedelta

# Initialize FastMCP server
mcp = FastMCP("nimbus")

# Resources for our weather logs
API_BASE = "http://api.weatherapi.com/v1"
API_KEY = "9255b38676c84a8b81603041250808"

# Helpers
async def make_weatherapi_request(endpoint: str, location: str, **kwargs) -> Optional[Dict]:
    """
    Makes a request to the WeatherAPI with proper query parameters and error handling.
    
    Args:
        endpoint: API endpoint (e.g. 'current.json', 'history.json')
        location: Location string (city name or "lat,lon")
        **kwargs: Additional query parameters (like dt=YYYY-MM-DD)
    """
    url = f"{API_BASE}/{endpoint}"
    params = {
        "key": API_KEY,
        "q": location,
        **kwargs
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as http_err:
            print(f"HTTP error: {http_err.response.status_code}")
            print(f"Response body: {http_err.response.text}")
        except Exception as e:
            print(f"General error: {str(e)}")
        return None


async def test():
    data = await make_weatherapi_request("current.json", "10.8231,106.6297")
    print(data)

def format_current_weather(data) -> str:
    """Format current weather data into readable text with cute emojis."""
    location = data["location"]
    current = data["current"]
    
    # Header with location
    result = f"📍 Current Weather: {location['name']}, {location['region']}, {location['country']}\n"
    result += f"🕒 Updated: {current['last_updated']}\n"
    result += "─" * 50 + "\n"
    
    # Main conditions
    result += f"🌡️ Temperature: {current['temp_c']}°C ({current['temp_f']}°F)\n"
    result += f"🤒 Feels like: {current['feelslike_c']}°C ({current['feelslike_f']}°F)\n"
    result += f"🌤️ Condition: {current['condition']['text']}\n"
    
    # Wind and atmosphere
    result += f"💨 Wind: {current['wind_kph']} km/h {current['wind_dir']}\n"
    result += f"💧 Humidity: {current['humidity']}%\n"
    result += f"📏 Pressure: {current['pressure_mb']} mb\n"
    result += f"👁️ Visibility: {current['vis_km']} km\n"
    
    # UV index if available
    if current.get('uv'):
        uv_level = current['uv']
        if uv_level <= 2:
            uv_emoji = "🟢"
        elif uv_level <= 5:
            uv_emoji = "🟡"
        elif uv_level <= 7:
            uv_emoji = "🟠"
        else:
            uv_emoji = "🔴"
        result += f"{uv_emoji} UV Index: {uv_level}\n"
    
    return result


def format_forecast(data) -> str:
    """Format forecast data into readable text with cute emojis."""
    location = data["location"]
    forecast_days = data["forecast"]["forecastday"]
    
    # Header
    result = f"📍 Weather Forecast: {location['name']}, {location['region']}, {location['country']}\n"
    result += f"📅 {len(forecast_days)}-day forecast\n"
    result += "═" * 60 + "\n\n"
    
    for i, day_data in enumerate(forecast_days):
        date_str = day_data["date"]
        day = day_data["day"]
        astro = day_data["astro"]
        
        # Date header with day number
        day_emoji = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"][i] if i < 10 else "📅"
        result += f"{day_emoji} {date_str}\n"
        result += "─" * 20 + "\n"
        
        # Temperature and conditions
        result += f"🌡️ High/Low: {day['maxtemp_c']}°C / {day['mintemp_c']}°C\n"
        result += f"🌤️ Condition: {day['condition']['text']}\n"
        
        # Precipitation chances with cute emojis
        if day['daily_chance_of_rain'] > 0:
            rain_emoji = "🌧️" if day['daily_chance_of_rain'] > 50 else "🌦️"
            result += f"{rain_emoji} Rain chance: {day['daily_chance_of_rain']}%\n"
        if day['daily_chance_of_snow'] > 0:
            snow_emoji = "❄️" if day['daily_chance_of_snow'] > 50 else "🌨️"
            result += f"{snow_emoji} Snow chance: {day['daily_chance_of_snow']}%\n"
        
        # Precipitation amounts (only if significant)
        if day.get('totalprecip_mm', 0) > 0:
            result += f"💧 Precipitation: {day['totalprecip_mm']} mm\n"
        
        # Wind and humidity
        result += f"💨 Max wind: {day['maxwind_kph']} km/h\n"
        result += f"💦 Humidity: {day['avghumidity']}%\n"
        
        # Sun times
        result += f"🌅 Sunrise: {astro['sunrise']} | 🌅 Sunset: {astro['sunset']}\n"
        
        result += "\n"
    
    return result

def format_historical_weather(data) -> str:
    """Format historical weather data into readable text with cute emojis."""
    location = data["location"]
    forecast_day = data["forecast"]["forecastday"][0]  # Historical data uses forecast format
    date_str = forecast_day["date"]
    day = forecast_day["day"]
    astro = forecast_day["astro"]
    
    # Header
    result = f"📍 Historical Weather: {location['name']}, {location['region']}, {location['country']}\n"
    result += f"📅 Date: {date_str}\n"
    result += "─" * 50 + "\n"
    
    # Temperature summary
    result += f"🔥 High: {day['maxtemp_c']}°C ({day['maxtemp_f']}°F)\n"
    result += f"🧊 Low: {day['mintemp_c']}°C ({day['mintemp_f']}°F)\n"
    result += f"🌡️ Average: {day['avgtemp_c']}°C ({day['avgtemp_f']}°F)\n"
    
    # Conditions
    result += f"🌤️ Condition: {day['condition']['text']}\n"
    
    # Wind and atmosphere
    result += f"💨 Max wind: {day['maxwind_kph']} km/h\n"
    result += f"💧 Average humidity: {day['avghumidity']}%\n"
    result += f"👁️ Average visibility: {day['avgvis_km']} km\n"
    
    # Precipitation (only if there was any)
    if day.get('totalprecip_mm', 0) > 0:
        result += f"💧 Total precipitation: {day['totalprecip_mm']} mm\n"
    
    # Sun times
    result += f"🌅 Sunrise: {astro['sunrise']} | 🌇 Sunset: {astro['sunset']}\n"
    
    return result

def format_alerts(data) -> str:
    """Format weather alerts into readable text with cute emojis."""
    location = data["location"]
    
    # Header
    result = f"📍 Weather Alerts: {location['name']}, {location['region']}, {location['country']}\n"
    result += f"🕒 Checked: {data['current']['last_updated']}\n"
    result += "═" * 60 + "\n\n"
    
    if "alerts" in data and data["alerts"]["alert"]:
        result += "⚠️ ACTIVE WEATHER ALERTS ⚠️\n\n"
        
        for i, alert in enumerate(data["alerts"]["alert"], 1):
            # Severity emoji mapping
            severity_emojis = {
                "Minor": "🟡",
                "Moderate": "🟠", 
                "Severe": "🔴",
                "Extreme": "🚨"
            }
            severity_emoji = severity_emojis.get(alert.get('severity', ''), "⚠️")
            
            result += f"{severity_emoji} Alert #{i}: {alert['headline']}\n"
            result += f"📊 Severity: {alert['severity']}\n"
            result += f"🌍 Areas: {alert['areas']}\n"
            result += f"⏰ Active: {alert['effective']} to {alert['expires']}\n"
            
            # Description (truncate if very long)
            desc = alert['desc']
            if len(desc) > 300:
                desc = desc[:300] + "..."
            result += f"📝 Details: {desc}\n"
            
            # Instructions if available
            if alert.get('instruction'):
                instruction = alert['instruction']
                if len(instruction) > 200:
                    instruction = instruction[:200] + "..."
                result += f"💡 Instructions: {instruction}\n"
            
            result += "─" * 40 + "\n\n"
    else:
        result += "✅ No active weather alerts at this time! 🌈\n"
    
    return result

# Now, we make the tools Nimbus can use to get the weather or get alerts
@mcp.tool()
async def get_current_weather(latitude: float, longitude: float) -> str:
    location = f"{latitude},{longitude}"
    data = await make_weatherapi_request("current.json", location)
    if not data:
        return "Unable to fetch current weather data."
    return format_current_weather(data)

@mcp.tool()
async def get_weather_forecast(latitude: float, longitude: float, days: int = 3) -> str:
    location = f"{latitude},{longitude}"
    data = await make_weatherapi_request("forecast.json", location, days=days)
    if not data:
        return "Unable to fetch forecast data."
    return format_forecast(data)

@mcp.tool()
async def get_historical_weather(latitude: float, longitude: float, date: str) -> str:
    """Get historical weather data for a specific date.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
        date: Date in YYYY-MM-DD format (up to 7 days ago for free tier)
    """
    # Validate date format
    try:
        from datetime import datetime
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return "Invalid date format. Please use YYYY-MM-DD format."
    
    location = f"{latitude},{longitude}"
    
    data = await make_weatherapi_request("history.json", location, dt=date)
    if not data:
        return f"Unable to fetch historical weather data for {date}."
    
    return format_historical_weather(data)

@mcp.tool()
async def get_weather_alerts(latitude: float, longitude: float) -> str:
    """Get active weather alerts for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    location = f"{latitude},{longitude}"
    
    data = await make_weatherapi_request("current.json", location, alerts="yes")
    if not data:
        return "Unable to fetch weather alerts."
    
    return format_alerts(data)

if __name__ == "__main__":
    asyncio.run(test())
    # Initialize and run the server
    mcp.run(transport='stdio')
