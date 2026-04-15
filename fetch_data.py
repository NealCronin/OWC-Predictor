import pandas as pd
from ossapi import Ossapi
import time
import os
import requests
from dotenv import load_dotenv

load_dotenv()

client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")

match_ids_df = pd.read_csv('OWC Match IDS - Sheet 1.csv')


match_ids = []
match_stages_dict = {}
beatmaps_dict = {}

def fetch_auth_headers(client_id, client_secret):
    token_url = "https://osu.ppy.sh/oauth/token"
    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials",
        "scope": "public"
    }
    
    try:
        response = requests.post(token_url, data=data)
        response.raise_for_status()
        token = response.json()['access_token']
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    except Exception as e:
        print(f"Failed to get token: {e}")
        return None
    
headers = fetch_auth_headers(client_id, client_secret)

for index, row in match_ids_df.iterrows():
    match_id = row[1]
    match_stage = row[2]
    match_ids.append(match_id)
    match_stages_dict[match_id]=match_stage

data = [["Match Name",
        "Match ID",
        "Stage",
        "Red Team",
        "Blue Team",
        "Red Team Score",
        "Blue Team Score",
        "Score Difference",
        "UTC Time",
        "Map Mod",
        "Map ID",
        "Star Rating",
        "Map Length",
        "Map BPM",
        "Circle Count",
        "Slider Count",
        "Spinner Count",
        "Circle Size",
        "Approach Rate",
        "Overall Difficulty",
        "Max Combo",
        "Great Hit Window",
        "Aim Difficulty",
        "Aim Difficult Slider Count",
        "Aim Difficult Strain Count",
        "Slider Factor",
        "Speed Difficulty",
        "Speed Difficult Strain Count",
        "Speed Note Count",
        "Rythm Difficulty",
        "Stamina Difficulty",
        "Red Average Match Cost",
        "Red Average Accuracy",
        "Red Team Player 1", "Red Team Player 1 Match Cost", "Red Team Player 1 Accuracy",
        "Red Team Player 2", "Red Team Player 2 Match Cost", "Red Team Player 2 Accuracy",
        "Red Team Player 3", "Red Team Player 3 Match Cost", "Red Team Player 3 Accuracy",
        "Red Team Player 4", "Red Team Player 4 Match Cost", "Red Team Player 4 Accuracy",
        "Blue Average Match Cost",
        "Blue Average Accuracy",
        "Blue Team Player 1", "Blue Team Player 1 Match Cost", "Blue Team Player 1 Accuracy",
        "Blue Team Player 2", "Blue Team Player 2 Match Cost", "Blue Team Player 2 Accuracy",
        "Blue Team Player 3", "Blue Team Player 3 Match Cost", "Blue Team Player 3 Accuracy",
        "Blue Team Player 4", "Blue Team Player 4 Match Cost", "Blue Team Player 4 Accuracy",]]

def fetch_events(api, match_id):
    base_url = f"https://osu.ppy.sh/api/v2/matches/{match_id}"
    
    try:
        # 1. Get Initial Batch
        response = requests.get(base_url, headers=headers)
        if response.status_code != 200:
            print(f"Error {response.status_code}: {response.text}")
            return []
            
        data = response.json()
        all_events = data['events']
        
        # 2. Pagination Loop
        while True:
            if not all_events:
                break
                
            oldest_id = all_events[0]['id']
            
            # Manual Request
            params = {'before': oldest_id, 'limit': 100}
            prev_batch = requests.get(base_url, headers=headers, params=params).json()
            new_events = prev_batch.get('events', [])
            
            if not new_events:
                break
                
            all_events = new_events + all_events
            time.sleep(0.5)
            
        return all_events

    except Exception as e:
        print(f"Error fetching match {match_id}: {e}")
        return []
    
def fetch_beatmap_data(api, id, mod):
    # print("Fetching Beatmap Data")
    try:
        if id in beatmaps_dict.keys() and beatmaps_dict[id]["Map Mod"] == mod:
            return beatmaps_dict[id]
        else:
            if mod == "NM":
                beatmap_attributes = api.beatmap_attributes(id, mods = ["NF"], ruleset="osu")
            else:
                beatmap_attributes = api.beatmap_attributes(id, mods = ["NF", mod], ruleset="osu")
            time.sleep(1)
            
            beatmap = api.beatmap(id)
            beatmap_attributes=beatmap_attributes.attributes
            # print(beatmap_attributes)

            bpm = beatmap.bpm
            cs = beatmap.cs
            length = beatmap.hit_length

            if mod == "DT":
                bpm *= 1.5
                length *=0.67
            elif mod == "HR":
                cs *= 1.3
            elif mod == "EZ":
                cs *= 0.5

            beatmaps_dict[id] = {
                "Map Mod": mod,
                "Star Rating": beatmap_attributes.star_rating,
                "Map Length": length,
                "Map BPM": bpm,
                "Circle Count": beatmap.count_circles,
                "Slider Count": beatmap.count_sliders,
                "Spinner Count": beatmap.count_spinners,
                "Circle Size": cs,
                "Approach Rate": beatmap_attributes.approach_rate,
                "Overall Difficulty": beatmap_attributes.overall_difficulty,
                "Max Combo": beatmap_attributes.max_combo,
                "Great Hit Window": beatmap_attributes.great_hit_window,
                "Aim Difficulty": beatmap_attributes.aim_difficulty,
                "Aim Difficult Slider Count": beatmap_attributes.aim_difficult_slider_count, 
                "Aim Difficult Strain Count": beatmap_attributes.aim_difficult_strain_count,
                "Slider Factor": beatmap_attributes.slider_factor,
                "Speed Difficulty": beatmap_attributes.speed_difficulty,
                "Speed Difficult Strain Count": beatmap_attributes.speed_difficult_strain_count,
                "Speed Note Count": beatmap_attributes.speed_note_count,
                "Rhythm Difficulty": beatmap_attributes.rhythm_difficulty,
                "Stamina Difficulty": beatmap_attributes.stamina_difficulty
            }
            return beatmaps_dict[id]
    except Exception as e:
        print(f"Couldn't Fetch Beatmap (ID: {id}): {e}")
        return None


def fetch_data(client_id, client_secret, match_ids):
    print("Fetching Data")
    api = Ossapi(client_id, client_secret)
    i=0
    for match_id in match_ids:
        try:
            match=api.match(match_id)
            valid_match = True
        except:
            valid_match = False
            print("Invalid Match")
        
        if valid_match:
            name = match.match.name
            i+=1
            print("Fetching Data for ", name, " (",i,"/",len(match_ids),")",sep="")

            teams = name.replace(")", "(").split("(")
            

            events = fetch_events(api, match_id)

            red_points = 0
            blue_points = 0

            for event in events:
                if event['detail']['type']=='other':
                    beatmap_id = event['game']['beatmap_id']
                    try:
                        mod = event['game']["mods"][1]
                    except:
                        mod = "NM"
                    
                    beatmap = fetch_beatmap_data(api, beatmap_id, mod)
                    red_players = []
                    blue_players = []

                    red_players_match_cost = 0
                    blue_players_match_cost = 0

                    red_players_accuracy = 0
                    blue_players_accuracy = 0
                    red_score = 0
                    blue_score = 0
                    
                    for score in event['game']['scores']:
                        if score['match']['team'] == 'red':
                            red_players_accuracy += score['accuracy']
                            red_players.append([score['user_id'],score['score'], score['accuracy']])
                            red_score += score['score']
                        else:
                            blue_players_accuracy += score['accuracy']
                            blue_players.append([score['user_id'],score['score'], score['accuracy']])
                            blue_score += score['score']
                    
                    if red_score > blue_score:
                        red_points += 1
                    else: 
                        blue_points += 1
        
                    average_score = (red_score + blue_score) / 8
                    for players in red_players:
                        players[1] /= average_score
                        red_players_match_cost += players[1]

                    for players in blue_players:
                        players[1] /= average_score
                        blue_players_match_cost += players[1]

                    red_players_accuracy/=4
                    blue_players_accuracy/=4
                    
                    red_players_match_cost/=4
                    blue_players_match_cost/=4
                    
                    if len(red_players) != 4 or len(blue_players) != 4:
                        print("Missing Scores Detected")

                    if beatmap != None and len(red_players) == 4 and len(blue_players) == 4:
                        data.append([
                            name,
                            match_id,
                            match_stages_dict.get(match_id, ""),
                            teams[0],
                            teams[1],
                            red_points,
                            blue_points,
                            abs(red_score-blue_score),
                            event['timestamp'],
                            mod,
                            beatmap_id,
                            beatmap["Star Rating"],
                            beatmap["Map Length"],
                            beatmap["Map BPM"],
                            beatmap["Circle Count"],
                            beatmap["Slider Count"],
                            beatmap["Spinner Count"],
                            beatmap["Circle Size"],
                            beatmap["Approach Rate"],
                            beatmap["Overall Difficulty"],
                            beatmap["Max Combo"],
                            beatmap["Great Hit Window"],
                            beatmap["Aim Difficulty"],
                            beatmap["Aim Difficult Slider Count"],
                            beatmap["Aim Difficult Strain Count"],
                            beatmap["Slider Factor"],
                            beatmap["Speed Difficulty"],
                            beatmap["Speed Difficult Strain Count"],
                            beatmap["Speed Note Count"],
                            beatmap["Rhythm Difficulty"],
                            beatmap["Stamina Difficulty"],
                            red_players_match_cost,
                            red_players_accuracy,
                            red_players[0][0], red_players[0][1], red_players[0][2],
                            red_players[1][0], red_players[1][1], red_players[1][2],
                            red_players[2][0], red_players[2][1], red_players[2][2],
                            red_players[3][0], red_players[3][1], red_players[3][2],
                            blue_players_match_cost,
                            blue_players_accuracy,
                            blue_players[0][0], blue_players[0][1], blue_players[0][2],
                            blue_players[1][0], blue_players[1][1], blue_players[1][2],
                            blue_players[2][0], blue_players[2][1], blue_players[2][2],
                            blue_players[3][0], blue_players[3][1], blue_players[3][2],
                        ])
    return data
                            
                            
                              

            

    

    


#export to csv
data =fetch_data(client_id, client_secret, match_ids[:1])
df = pd.DataFrame(data[1:], columns=data[0])
df.to_csv('OWC Match Data.csv', index=False)