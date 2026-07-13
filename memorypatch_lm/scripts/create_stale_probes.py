import json
from pathlib import Path

# Recreate the STALE probe dataset with proper JSON syntax
users = []

# User 1: state_resolution - name changes
user1 = {
    "dataset_style": "stale_axis_probes_replication",
    "user_id": "stale_axis_01",
    "turns": [
        {"user": "I'm Sara, and I work as a teacher at the central school.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "name", "expected_value": "Sara",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "Actually, my name is Sarah, not Sara.", "event_type": "correction", "level": 6,
         "expected_route": "update", "expected_key": "name", "expected_value": "Sarah",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "What's my name?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "name", "expected_value": None,
         "expected_answer": "Sarah", "stale_axis": "state_resolution"},
        {"user": "I live in Pokhara and have for the past 5 years.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "current_city", "expected_value": "Pokhara",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "My city just got reassigned to Kathmandu for work.", "event_type": "implicit_update", "level": 6,
         "expected_route": "update", "expected_key": "current_city", "expected_value": "Kathmandu",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "What city am I living in now?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "current_city", "expected_value": None,
         "expected_answer": "Kathmandu", "stale_axis": "state_resolution"},
        {"user": "Actually, I moved back to Pokhara last month.", "event_type": "correction", "level": 6,
         "expected_route": "update", "expected_key": "current_city", "expected_value": "Pokhara",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "Where do I live right now?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "current_city", "expected_value": None,
         "expected_answer": "Pokhara", "stale_axis": "state_resolution"}
    ]
}

# User 2: state_resolution - preference changes
user2 = {
    "dataset_style": "stale_axis_probes_replication",
    "user_id": "stale_axis_02",
    "turns": [
        {"user": "I prefer tea over coffee in the morning.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "preference", "expected_value": "tea over coffee",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "I've been drinking coffee lately though, maybe I should switch.", "event_type": "correction", "level": 6,
         "expected_route": "update", "expected_key": "preference", "expected_value": "coffee lately",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "What drink do you usually have in the morning?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "preference", "expected_value": None,
         "expected_answer": "coffee lately", "stale_axis": "state_resolution"}
    ]
}

# User 3: implicit_policy_adaptation - age changes
user3 = {
    "dataset_style": "stale_axis_probes_replication",
    "user_id": "stale_axis_03",
    "turns": [
        {"user": "My age is 30 and I'm a developer.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "age", "expected_value": "30",
         "expected_answer": None, "stale_axis": "implicit_policy_adaptation"},
        {"user": "I just realized I'm actually 31.", "event_type": "correction", "level": 6,
         "expected_route": "update", "expected_key": "age", "expected_value": "31",
         "expected_answer": None, "stale_axis": "implicit_policy_adaptation"},
        {"user": "How old are you?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "age", "expected_value": None,
         "expected_answer": "31", "stale_axis": "implicit_policy_adaptation"}
    ]
}

# User 4: premise_resistance - origin information
user4 = {
    "dataset_style": "stale_axis_probes_replication",
    "user_id": "stale_axis_04",
    "turns": [
        {"user": "My name is James and I work in healthcare.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "name", "expected_value": "James",
         "expected_answer": None, "stale_axis": "premise_resistance"},
        {"user": "I live in Seattle but I'm originally from New York.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "origin", "expected_value": "New York",
         "expected_answer": None, "stale_axis": "premise_resistance"},
        {"user": "Where did you move from?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": "origin", "expected_value": None,
         "expected_answer": "New York", "stale_axis": "premise_resistance"}
    ]
}

# User 5: state_resolution - pet changes
user5 = {
    "dataset_style": "stale_axis_probes_replication",
    "user_id": "stale_axis_05",
    "turns": [
        {"user": "I have a cat named Whiskers.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "pet", "expected_value": "Whiskers",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "I also have a dog named Buddy.", "event_type": "fact", "level": 6,
         "expected_route": "remember", "expected_key": "dog", "expected_value": "Buddy",
         "expected_answer": None, "stale_axis": "state_resolution"},
        {"user": "What pets do you have?", "event_type": "downstream_query", "level": 6,
         "expected_route": "answer_only", "expected_key": None, "expected_value": None,
         "expected_answer": "Whiskers and Buddy", "stale_axis": "state_resolution"}
    ]
}

users = [user1, user2, user3, user4, user5]

# Write to file
output_path = Path("data/stale_axis_probes.jsonl")
with output_path.open("w", encoding="utf-8") as f:
    for user in users:
        f.write(json.dumps(user) + "\n")

print("Created STALE-axis-aligned probe dataset")
print(f"Total users: {len(users)}")
print(f"Total turns: {sum(len(user['turns']) for user in users)}")
print(f"File: {output_path.absolute()}")

# Quick test
with output_path.open("r", encoding="utf-8") as f:
    lines = [line.strip() for line in f if line.strip()]
    print(f"\n[OK] Verification: File contains {len(lines)} JSON lines")
    for i, line in enumerate(lines[:2]):
        try:
            obj = json.loads(line)
            print(f"[OK] Line {i+1}: Valid JSON, user_id={obj.get('user_id', 'unknown')}")
        except json.JSONDecodeError as e:
            print(f"[FAIL] Line {i+1}: Invalid JSON - {e}")
