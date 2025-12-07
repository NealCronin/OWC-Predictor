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

#the first column should be the values for the year 2024
for index, row in match_ids_df.iterrows():
    match_id = row[0]
    match_stage = row[1]
    match_ids_dict[2024].append(match_id)
    match_stages_dict[match_id]=match_stage

year_data = [["Name", "Stage", "Red Team", "Blue Team", "Winner"]]

def get_events(api, match_id):
    match=api.match(match_id)
    all_events = match.events
    
    # We need headers for the manual request
    headers = {"Authorization": f"Bearer {api.access_token}"}
    
    print(f"  -> Pagination started. Initial count: {len(all_events)}")

    # 2. Loop until we hit the start of the match
    while True:
        # If the list is empty (rare), we can't find a reference point
        if not all_events:
            break
            
        # Get the ID of the OLDEST event in our current list (Index 0)
        first_event_id = all_events[0]['id']
        
        # 3. Ask API: "Give me 100 events that happened BEFORE this ID"
        url = f"https://osu.ppy.sh/api/v2/matches/{match_id}"
        params = {'before': first_event_id, 'limit': 100}
        
        try:
            prev_batch = requests.get(url, headers=headers, params=params).json()
            new_events = prev_batch.get('events', [])
            
            # If no events returned, we have reached the beginning (Warmups)
            if not new_events:
                print("  -> Reached start of match.")
                break
            
            # 4. PREPEND the older events to the front of our list
            # [Older Events] + [Current Events]
            all_events = new_events + all_events
            
            # Be nice to the API
            time.sleep(0.5)
            
        except Exception as e:
            print(f"Error during pagination: {e}")
            break

    return all_events

def fetch_match_data(client_id, client_secret, match_ids):
    api = Ossapi(client_id, client_secret)
    for match_id in match_ids:
        match=api.match(match_id)
        name = match.match.name
        # print("Fetching data for match:", name)
        teams = name.replace(")", "(").split("(")
        year_data.append([name, match_stages_dict[match_id], teams[1], teams[3]])

        allevents = get_events(api, match_id)

        for event in allevents:
            if event.game != None and event.game.id != None:
                print(api.beatmap(event.game.beatmap_id).rating)
                for score in event.game.scores:
                    print(api.user(score.user_id).username, score.total_score)

    

    

fetch_match_data(client_id, client_secret, match_ids_dict[2024])
# print(year_data)