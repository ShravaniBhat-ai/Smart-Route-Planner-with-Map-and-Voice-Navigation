
import requests
import folium
import tkinter as tk
from tkinter import messagebox, Toplevel, Label, Button, Scrollbar, Canvas, Frame
import webbrowser
import pyttsx3

# API Keys
ORS_API_KEY = "5b3ce3597851110001cf6248161fb2bb1552485c801f36572edbc76d"
OLAMAPS_API_KEY = "T4X6QNUywlWE1rWsOADfnxbJJ0Hv8Gz9QaMWzBoR"

# Initialize text-to-speech engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak(text):
    """Convert text to speech."""
    engine.say(text)
    engine.runAndWait()

def get_route_data(source, destination, profile="driving-car"):
    """Fetch route data from OpenRouteService."""
    source_coords = get_place_coordinates(source)
    destination_coords = get_place_coordinates(destination)

    if not source_coords or not destination_coords:
        return None, None, None, None, None

    base_url = f"https://api.openrouteservice.org/v2/directions/{profile}/geojson"
    coordinates = [source_coords[::-1], destination_coords[::-1]]
    response = requests.post(
        base_url,
        json={"coordinates": coordinates},
        headers={"Authorization": ORS_API_KEY, "Content-Type": "application/json"}
    )

    if response.status_code == 200:
        data = response.json()
        if data['features']:
            distance = data['features'][0]['properties']['segments'][0]['distance'] / 1000
            route_coords = data['features'][0]['geometry']['coordinates']
            intermediate_places = extract_intermediate_places(data)
            directions = extract_directions(data)
            return distance, route_coords, data, intermediate_places, directions
        else:
            messagebox.showerror("API Error", "No route found by ORS.")
            return None, None, None, None, None
    else:
        messagebox.showerror("API Error", f"Error: {response.status_code} - {response.text}")
        return None, None, None, None, None

def get_place_coordinates(place):
    """Fetch place coordinates using Olamaps API."""
    url = f"https://api.olamaps.io/places/v1/autocomplete?input={place}&api_key={OLAMAPS_API_KEY}"
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        predictions = data.get('predictions', [])
        if predictions:
            first_location = predictions[0].get('geometry', {}).get('location', {})
            if first_location:
                return (first_location['lat'], first_location['lng'])
    return None

def extract_intermediate_places(route_data):
    """Extract intermediate places from route data."""
    places = []
    for step in route_data['features'][0]['properties']['segments'][0]['steps']:
        place_name = step.get('name', None)
        if place_name and place_name not in places:
            places.append(place_name)
    return places

def extract_directions(route_data):
    """Extract step-by-step directions from route data."""
    steps = route_data['features'][0]['properties']['segments'][0]['steps']
    directions = []
    for step in steps:
        direction = step.get('instruction', '')
        if direction:
            directions.append(direction)
    return directions

def display_map(route_coords):
    """Display map with the route using Folium."""
    m = folium.Map(location=route_coords[0][::-1], zoom_start=12)

    folium.Marker(route_coords[0][::-1], popup="Source").add_to(m)
    folium.Marker(route_coords[-1][::-1], popup="Destination").add_to(m)

    folium.PolyLine(
        locations=[(lat, lon) for lon, lat in route_coords],
        weight=4
    ).add_to(m)

    map_path = "route_map.html"
    m.save(map_path)
    webbrowser.open(map_path)

def display_summary(distance, intermediate_places, route_coords, directions):
    """Display route summary and map."""
    summary_window = Toplevel(root)
    summary_window.title("Route Summary")
    summary_window.geometry("400x400")
    summary_window.configure(bg='#f0f8ff')

    canvas = Canvas(summary_window, bg='#f0f8ff')
    scrollbar = Scrollbar(summary_window, orient="vertical", command=canvas.yview)
    scrollable_frame = Frame(canvas, bg='#f0f8ff')

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    Label(scrollable_frame, text=f"Total Distance: {distance:.2f} km", font=("Arial", 14), bg='#f0f8ff').pack(pady=10)
    Label(scrollable_frame, text="Intermediate Places:", font=("Arial", 14, "bold"), bg='#f0f8ff').pack(pady=5)
    for idx, place in enumerate(intermediate_places):
        Label(scrollable_frame, text=f"{idx + 1}. {place}", font=("Arial", 12), bg='#f0f8ff').pack()

    Label(scrollable_frame, text="Directions:", font=("Arial", 14, "bold"), bg='#f0f8ff').pack(pady=5)
    for idx, direction in enumerate(directions):
        Label(scrollable_frame, text=f"{idx + 1}. {direction}", font=("Arial", 12), bg='#f0f8ff').pack()
        speak(direction)

    Button(scrollable_frame, text="Show Map", command=lambda: display_map(route_coords)).pack(pady=20)
    Button(scrollable_frame, text="OK", command=summary_window.destroy).pack(pady=10)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

def calculate_route_distance():
    source = source_entry.get()
    destination = destination_entry.get()

    if not source or not destination:
        messagebox.showerror("Input Error", "Please enter both source and destination.")
        return

    distance, route_coords, route_data, intermediate_places, directions = get_route_data(source, destination)

    if distance is None:
        return

    display_summary(distance, intermediate_places, route_coords, directions)

# Tkinter GUI
root = tk.Tk()
root.title("Route Distance Calculator")
root.geometry("500x400")
root.configure(bg='#e6f7ff')

Label(root, text="Source:", font=("Arial", 14), bg='#e6f7ff').pack(pady=5)
source_entry = tk.Entry(root, width=60, font=("Arial", 12))
source_entry.pack(pady=5)

Label(root, text="Destination:", font=("Arial", 14), bg='#e6f7ff').pack(pady=5)
destination_entry = tk.Entry(root, width=60, font=("Arial", 12))
destination_entry.pack(pady=5)

calculate_button = tk.Button(root, text="Calculate Route Distance", font=("Arial", 14), command=calculate_route_distance)
calculate_button.pack(pady=20)

root.mainloop()
