<div dir="rtl">

# MCP Weather Agent (USA & Israel)

פרויקט המדגים שילוב של **Model Context Protocol (MCP)**, **Playwright** ומודל השפה **Gemini** (`google-genai`) לצורך קבלת תחזיות והתראות מזג אוויר בזמן אמת מארה"ב ומישראל.

## מטרת הפרויקט
המערכת מפעילה Agent שיחתי (`host.py`) המתחבר לשני שרתי MCP במקביל ומבצע תהליך אוטונומי של קריאה לכלים (Tool Calling):

- **שרת מזג אוויר לארה"ב (`weather_USA.py`):** שליפת התראות ותחזיות מזג אוויר באמצעות הכלים `get_alerts_in_USA` ו-`get_forecast_in_USA`.
- **שרת מזג אוויר לישראל (`weather_Israel.py`):** שימוש ב-Playwright כדי לפתוח את האתר `weather2day.co.il`, לחפש עיר, לבחור את התוצאה הראשונה מהרשימה, לחלץ את תוכן הדף ולנקות אותו באמצעות JavaScript כדי ש-Gemini יוכל לסכם את התחזית. הכלים הזמינים:
  - `open_weather_forecast_israel`
  - `enter_weather_forecast_city_israel`
  - `select_weather_forecast_city_israel`
  - `get_weather_forecast_content_israel`

## דרישות מוקדמות
- Python
- [uv](https://docs.astral.sh/uv/) לניהול סביבה וחבילות
- מפתח API תקין של Gemini (`GEMINI_API_KEY`)

## איך להריץ את הפרויקט

1. שכפול המאגר וכניסה לתיקיית הפרויקט:

<div dir="ltr">

```bash
git clone [https://github.com/Michal-Rosner/MCP_with_Playwright_Project.git](https://github.com/Michal-Rosner/MCP_with_Playwright_Project.git)
cd MCP_with_Playwright_Project
