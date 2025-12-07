import pandas as pd
from ossapi import Ossapi
import time
import os
import requests

client_id = "11775"
client_secret = "atzsFuwiYWeO3SMTopEk1Kuuk9Y2HVUusXgc62co"

#read csv file for match ids
match_ids_df = pd.read_csv('OWC Match IDS - 2024.csv')

match_ids_dict = {}
match_stages_dict = {}

match_ids_dict[2024] = []

def get_auth_headers(client_id, client_secret):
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
    
headers = get_auth_headers(client_id, client_secret)

#the first column should be the values for the year 2024
for index, row in match_ids_df.iterrows():
    match_id = row[0]
    match_stage = row[1]
    match_ids_dict[2024].append(match_id)
    match_stages_dict[match_id]=match_stage

year_data = [["Name",
                "Stage",
                "Red Team",
                "Blue Team",
                "Red Team Score",
                "Blue Team Score",
                "Winner",
                "Average Star Rating Played",
                "UTC Time",
                "Red Average Match Cost",
                "Red Average Accuracy",
                "Red Team Player 1",
                "Red Team Player 1 Match Cost",
                "Red Team Player 2",
                "Red Team Player 2 Match Cost",
                "Red Team Player 3",
                "Red Team Player 3 Match Cost",
                "Red Team Player 4",
                "Red Team Player 4 Match Cost",
                "Red Team Player 5",
                "Red Team Player 5 Match Cost",
                "Red Team Player 6",
                "Red Team Player 6 Match Cost",
                "Red Team Player 7",
                "Red Team Player 7 Match Cost",
                "Red Team Player 8",
                "Red Team Player 8 Match Cost",
                "Blue Average Accuracy",
                "Blue Average Match Cost",
                "Blue Team Player 1",
                "Blue Team Player 1 Match Cost",
                "Blue Team Player 2",
                "Blue Team Player 2 Match Cost",
                "Blue Team Player 3",
                "Blue Team Player 3 Match Cost",
                "Blue Team Player 4",
                "Blue Team Player 4 Match Cost",
                "Blue Team Player 5",
                "Blue Team Player 5 Match Cost",
                "Blue Team Player 6",
                "Blue Team Player 6 Match Cost",
                "Blue Team Player 7",
                "Blue Team Player 7 Match Cost",
                "Blue Team Player 8",
                "Blue Team Player 8 Match Cost"]]

def get_events(api, match_id):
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

def get_data(client_id, client_secret, match_ids):
    api = Ossapi(client_id, client_secret)
    for match_id in match_ids:
        match=api.match(match_id)
        name = match.match.name
        # print("Fetching data for match:", name)
        teams = name.replace(")", "(").split("(")
        

        events = get_events(api, match_id)

        red_points = 0
        blue_points = 0

        red_players_match_cost_dict = {}
        blue_players_match_cost_dict = {}

        red_players_accuracy = 0
        blue_players_accuracy = 0
        

        match_star_rating = 0

        num_maps=0

        for event in events:
            if event['detail']['type']=='other':
                num_maps+=1
                red_score = 0
                blue_score = 0
                for score in event['game']['scores']:
                    if score['match']['team'] == 'red':
                        red_players_accuracy += score['accuracy']
                        if score['user_id'] not in red_players_match_cost_dict.keys():
                            red_players_match_cost_dict[score['user_id']] = []
                        red_players_match_cost_dict[score['user_id']].append(score['score'])
                        red_score += score['score']
                    else:
                        blue_players_accuracy += score['accuracy']
                        if score['user_id'] not in blue_players_match_cost_dict.keys():
                            blue_players_match_cost_dict[score['user_id']] = []
                        blue_players_match_cost_dict[score['user_id']].append(score['score'])
                        blue_score += score['score']
                
                if red_score > blue_score:
                    red_points += 1
                else: 
                    blue_points += 1
    
                average_score = (red_score + blue_score) / 8
                for players in red_players_match_cost_dict.keys():
                    red_players_match_cost_dict[players][-1] = red_players_match_cost_dict[players][-1] / average_score
                for players in blue_players_match_cost_dict.keys():
                    blue_players_match_cost_dict[players][-1] = blue_players_match_cost_dict[players][-1] / average_score
                try:
                    match_star_rating += api.beatmap(event['game']['beatmap_id']).difficulty_rating
                except:
                    match_star_rating += match_star_rating/num_maps
        match_star_rating = match_star_rating / num_maps
        red_players_accuracy = red_players_accuracy / (num_maps * 4)
        blue_players_accuracy = blue_players_accuracy / (num_maps * 4)

        #update the match cost dicts to give each player thier average match cost
        for player in red_players_match_cost_dict.keys():
            red_players_match_cost_dict[player] = sum(red_players_match_cost_dict[player]) / len(red_players_match_cost_dict[player])
        for player in blue_players_match_cost_dict.keys():
            blue_players_match_cost_dict[player] = sum(blue_players_match_cost_dict[player]) / len(blue_players_match_cost_dict[player])

        red_avg_match_cost = sum(red_players_match_cost_dict.values()) / len(red_players_match_cost_dict)
        blue_avg_match_cost = sum(blue_players_match_cost_dict.values()) / len(blue_players_match_cost_dict)
        
        year_data.append([name, 
                          match_stages_dict[match_id], 
                          teams[1].strip(), 
                          teams[3].strip(), 
                          red_points,
                          blue_points,
                          'Red' if red_points > blue_points else 'Blue',
                          match_star_rating,
                          events[0]['timestamp'][11:-6],
                            red_avg_match_cost,
                            red_players_accuracy,
                            red_players_match_cost_dict.keys()[0] if len(red_players_match_cost_dict.keys())>0 else None,
                            red_players_match_cost_dict.values()[0] if len(red_players_match_cost_dict.values())>0 else None,
                            red_players_match_cost_dict.keys()[1] if len(red_players_match_cost_dict.keys())>1 else None,
                            red_players_match_cost_dict.values()[1] if len(red_players_match_cost_dict.values())>1 else None,
                            red_players_match_cost_dict.keys()[2] if len(red_players_match_cost_dict.keys())>2 else None,
                            red_players_match_cost_dict.values()[2] if len(red_players_match_cost_dict.values())>2 else None,
                            red_players_match_cost_dict.keys()[3] if len(red_players_match_cost_dict.keys())>3 else None,
                            red_players_match_cost_dict.values()[3] if len(red_players_match_cost_dict.values())>3 else None,
                            red_players_match_cost_dict.keys()[4] if len(red_players_match_cost_dict.keys())>4 else None,
                            red_players_match_cost_dict.values()[4] if len(red_players_match_cost_dict.values())>4 else None,
                            red_players_match_cost_dict.keys()[5] if len(red_players_match_cost_dict.keys())>5 else None,
                            red_players_match_cost_dict.values()[5] if len(red_players_match_cost_dict.values())>5 else None,
                            red_players_match_cost_dict.keys()[6] if len(red_players_match_cost_dict.keys())>6 else None,
                            red_players_match_cost_dict.values()[6] if len(red_players_match_cost_dict.values())>6 else None,
                            red_players_match_cost_dict.keys()[7] if len(red_players_match_cost_dict.keys())>7 else None,
                            red_players_match_cost_dict.values()[7] if len(red_players_match_cost_dict.values())>7 else None,
                            blue_players_accuracy,
                            blue_avg_match_cost,
                            blue_players_match_cost_dict.keys()[0] if len(blue_players_match_cost_dict.keys())>0 else None,
                            blue_players_match_cost_dict.values()[0] if len(blue_players_match_cost_dict.values())>0 else None,
                            blue_players_match_cost_dict.keys()[1] if len(blue_players_match_cost_dict.keys())>1 else None,
                            blue_players_match_cost_dict.values()[1] if len(blue_players_match_cost_dict.values())>1 else None,
                            blue_players_match_cost_dict.keys()[2] if len(blue_players_match_cost_dict.keys())>2 else None,
                            blue_players_match_cost_dict.values()[2] if len(blue_players_match_cost_dict.values())>2 else None,
                            blue_players_match_cost_dict.keys()[3] if len(blue_players_match_cost_dict.keys())>3 else None,
                            blue_players_match_cost_dict.values()[3] if len(blue_players_match_cost_dict.values())>3 else None,
                            blue_players_match_cost_dict.keys()[4] if len(blue_players_match_cost_dict.keys())>4 else None,
                            blue_players_match_cost_dict.values()[4] if len(blue_players_match_cost_dict.values())>4 else None,
                            blue_players_match_cost_dict.keys()[5] if len(blue_players_match_cost_dict.keys())>5 else None,
                            blue_players_match_cost_dict.values()[5] if len(blue_players_match_cost_dict.values())>5 else None,
                            blue_players_match_cost_dict.keys()[6] if len(blue_players_match_cost_dict.keys())>6 else None,
                            blue_players_match_cost_dict.values()[6] if len(blue_players_match_cost_dict.values())>6 else None,
                            blue_players_match_cost_dict.keys()[7] if len(blue_players_match_cost_dict.keys())>7 else None,
                            blue_players_match_cost_dict.values()[7] if len(blue_players_match_cost_dict.values())>7 else None
                          ])
        
    return year_data
                            
                            
                              

            

    

    


#export to csv
data = get_data(client_id, client_secret, match_ids_dict[2024])
df = pd.DataFrame(data[1:], columns=data[0])
df.to_csv('OWC 2024 Match Data.csv', index=False)