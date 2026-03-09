import streamlit as st
import google.generativeai as genai
import json
import os
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
import pandas as pd
import pydeck as pdk

# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-2.5-flash')

# Configure geolocator
geolocator = Nominatim(user_agent="water_safety_app")

# Page setup
st.set_page_config(
    page_title="Water Born Diseases Checker",
    page_icon="💧",
    layout="centered"
)

st.title("💧 Water Born Diseases Checker")
st.markdown("Enter water details to check safety and view location on map.")

# Input fields
city = st.text_input("Enter City Name")
state = st.text_input("Enter State Name")
ph_value = st.number_input("Enter pH Value of Water", min_value=0.0, max_value=14.0, step=0.1)

# Bacteria list
bacteria_list = [
    "Vibrio cholerae",
    "Salmonella typhi",
    "Escherichia coli",
    "Shigella",
    "Legionella",
    "Campylobacter",
    "Giardia lamblia",
    "Cryptosporidium",
    "Hepatitis A virus",
    "Norovirus",
    "Not in list"
]

selected_bacteria = st.multiselect(
    "Select water borne bacteria",
    options=bacteria_list
)

# Submit button
if st.button("Check Water Safety"):

    if not city or not state or not selected_bacteria:
        st.error("Please fill all fields and select at least one bacteria.")
    else:
        with st.spinner("Checking water safety..."):
            prompt = f"""
            The water in city {city}, state {state} has a pH value of {ph_value} and contains the following bacteria: {', '.join(selected_bacteria)}.

            Based on this information, only answer in the following format:
            {{
                "status": "Water is safe" or "Water is not safe",
                "diseases": ["disease1", "disease2"]
            }}

            If the water is safe, leave the diseases list empty.
            Do not explain anything else.
            """

            try:
                chat_session = model.start_chat(
                    history=[{
                        "role": "user",
                        "parts": [prompt]
                    }]
                )

                response = chat_session.send_message("Please respond only in the requested JSON format.")
                cleaned_text = response.text.strip().replace('```json', '').replace('```', '')
                data = json.loads(cleaned_text)

                water_safe = data["status"].lower() == "water is safe"

                if water_safe:
                    st.success("💚 Water is safe")
                else:
                    st.error("🚨 Water is not safe")
                    if data.get("diseases"):
                        st.markdown("### Identified Diseases:")
                        for disease in data["diseases"]:
                            st.markdown(f"- {disease}")

            except Exception as e:
                st.error("Failed to check water safety. Please try again.")
                st.exception(e)
                water_safe = None

        # Geocode and display map with pydeck
        with st.spinner("Locating city on map..."):
            try:
                location = geolocator.geocode(f"{city}, {state}")
                if location:
                    df = pd.DataFrame({
                        'lat': [location.latitude],
                        'lon': [location.longitude],
                        'color': [[0, 255, 0] if water_safe else [255, 0, 0]]
                    })

                    st.pydeck_chart(pdk.Deck(
                        map_style='mapbox://styles/mapbox/streets-v11',
                        initial_view_state=pdk.ViewState(
                            latitude=location.latitude,
                            longitude=location.longitude,
                            zoom=10,
                            pitch=0,
                        ),
                        layers=[
                            pdk.Layer(
                                'ScatterplotLayer',
                                data=df,
                                get_position='[lon, lat]',
                                get_fill_color='color',
                                get_radius=500,
                                pickable=True
                            )
                        ]
                    ))

                    st.markdown(f"**Location:** {location.address}")
                else:
                    st.warning("Could not locate the city.")
            except Exception as e:
                st.error("Failed to locate the city.")
                st.exception(e)

st.markdown("---")
st.markdown("Made with 💧 using Streamlit ")
st.markdown("|Sarthak Borse|Pranav borse|Sarthak deshmukh|Aryan Bhosale|Akash ghanekar|Deepika bhoi|")
