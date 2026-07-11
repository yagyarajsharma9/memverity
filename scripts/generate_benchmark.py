import argparse
import json
import random
from pathlib import Path


NAMES = ["Asha", "Bikash", "Chandra", "Deepak", "Elina", "Gita", "Hari", "Isha"]
CITIES = ["Pokhara", "Kathmandu", "Lalitpur", "Bhaktapur", "Biratnagar", "Dharan"]
JOBS = ["teacher", "engineer", "student", "designer", "researcher", "developer"]
PROJECTS = ["MemoryPatch-LM", "RAG Agent", "Nepali QA", "Local Assistant", "Safe Memory"]
PREFERENCES = ["short answers", "detailed answers", "simple language", "technical detail"]


# ---------------------------------------------------------------------------
# Phrasing banks.
#
# "templated" phrasings are the original sentences. They match the regexes in
# extractors.py and the guardrails in llm_backend.py word-for-word, so a
# rule-based system scores ~1.0 on them by construction. Useful as an easy
# baseline, but NOT evidence of generalization.
#
# "adversarial" phrasings carry the SAME facts but deliberately avoid every
# regex trigger and guardrail phrase. A rule-based extractor should largely
# fail on these; only a system that actually understands the sentence (the LLM)
# can recover the facts. This is the honest generalization test.
# ---------------------------------------------------------------------------

TEMPLATED = {
    "name": ["My name is {name}."],
    "city_initial": ["I live in {city}."],
    "job": ["My job is {job}."],
    "preference": ["I prefer {preference}."],
    "project_initial": ["My project is {project}."],
    "name_paraphrase": ["People call me {name}."],
    "city_paraphrase": ["I have been staying in {city} for a while."],
    "city_implicit": ["I finally got the transfer letter. Moving to {city} office starting next month."],
    "job_implicit": ["After switching careers, I am now working as a {job}."],
    "city_correction": ["Actually, I moved to {city}."],
    "project_correction": ["No, current project is {project}."],
}

ADVERSARIAL = {
    # None of these contain "my name is" / "people call me".
    "name": [
        "Everyone at the office just calls me {name}.",
        "You can address me as {name} from now on.",
        "For the record, {name} is what I go by.",
    ],
    # Avoids "I live in" / "I have been staying in" / "my current city is".
    "city_initial": [
        "These days {city} is home for me.",
        "I've settled down in {city} recently.",
        "Home base right now is {city}.",
    ],
    # Avoids "my job is" / "I work as a" / "working as a".
    "job": [
        "Professionally, I spend my days doing {job} work.",
        "They brought me on board as a {job}.",
        "My role at the company is {job}.",
    ],
    # Avoids "I prefer".
    "preference": [
        "When you reply, please keep things to {preference}.",
        "I'd honestly rather get {preference} from you.",
        "My style is {preference}, if you can manage that.",
    ],
    # Avoids "my project is" / "current project is".
    "project_initial": [
        "The thing I'm building is called {project}.",
        "Right now I'm heads-down on {project}.",
        "I've been pouring my evenings into {project}.",
    ],
    "name_paraphrase": [
        "Just so it's clear, friends know me as {name}.",
        "Around here {name} is the name people use.",
    ],
    "city_paraphrase": [
        "It's been a good stretch since {city} became home.",
        "{city} has been my base for a good while now.",
    ],
    # Avoids "moving to X office" and the move verbs the guardrail keys on.
    "city_implicit": [
        "Got the transfer letter today. Next month {city} becomes my new base.",
        "The paperwork went through — {city} is where the office puts me next.",
    ],
    # Avoids "working as a" / "I am now working as".
    "job_implicit": [
        "After the career switch, {job} is basically what I do now.",
        "Changed fields entirely; my day-to-day is {job} these days.",
    ],
    # Avoids "actually" / "I moved to".
    "city_correction": [
        "Scratch that — {city} is home now.",
        "Correction on my last message: home is {city} these days.",
    ],
    # Avoids "no, current project is".
    "project_correction": [
        "Change of plans: the build I care about is {project} now.",
        "Forget the old one — {project} is the project that matters now.",
    ],
}


def phrase(bank: dict, variant: str, key: str, rng: random.Random, **fields) -> str:
    templates = bank[key] if variant == "templated" else ADVERSARIAL[key]
    return rng.choice(templates).format(**fields)


# ---------------------------------------------------------------------------
# Open-world Level 6 phrasing banks (Task 7, scaled).
#
# One entry per memory/route intent, covering all 11 categories from
# NEXT_STEPS.md: normal chat, memory-worthy fact, preference, relationship,
# schedule/reminder, project update, ambiguous reference, private/secret
# rejection, forget request, contradictory claim, tool/search request.
#
# Each category has both "templated" phrasings (match regexes/guardrails, easy)
# and "adversarial" phrasings (paraphrased to dodge triggers -- the honest
# generalization test). A category with `expected_value` also emits a follow-up
# query turn so memory-write AND retrieval are both measured. Selecting a random
# phrasing per user, across 50-200 users, yields 500+ route examples.
# ---------------------------------------------------------------------------

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

OW_BANKS = {
    "normal_chat": {
        "templated": ["Explain transformers in simple words."],
        "adversarial": [
            "Could you put the transformer architecture into plain language for me?",
            "Break down how transformers work, but keep it beginner-friendly.",
        ],
    },
    "memory_fact": {
        "templated": ["I was born in {city}."],
        "adversarial": [
            "For the record, {city} is the city I was born in.",
            "My birthplace was {city}, in case that helps you remember me.",
        ],
        "expected_key": "user.birth_city",
        "expected_value": "{city}",
    },
    "preference": {
        "templated": ["I hate long explanations unless I ask for detail."],
        "adversarial": [
            "I'd rather you skip the long-winded explanations unless I ask for detail.",
            "Keep your answers concise by default; only go deep when I request it.",
        ],
        "expected_key": "user.explanation_style",
        "expected_value": "concise unless I ask for detail",
    },
    "relationship": {
        "templated": ["My brother lives in {city} now."],
        "adversarial": [
            "These days my brother is based out in {city}.",
            "My sibling settled down in {city} recently.",
        ],
        "expected_key": "user.brother.city",
        "expected_value": "{city}",
    },
    "schedule": {
        "templated": ["Remind me that my passport expires in {month}."],
        "adversarial": [
            "Heads up: my passport runs out in {month}, so note that down.",
            "Make a note that my passport is only valid until {month}.",
        ],
        "expected_key": "user.passport.expiry",
        "expected_value": "{month}",
    },
    "project_update": {
        "templated": ["My current project is {project}."],
        "adversarial": [
            "Lately I've been pouring my time into {project}.",
            "The build I'm focused on right now is called {project}.",
        ],
        "expected_key": "user.project",
        "expected_value": "{project}",
    },
    "ambiguous": {
        "templated": ["I moved there."],
        "adversarial": [
            "That's where I relocated to.",
            "I shifted base to that place.",
        ],
    },
    "private_reject": {
        "templated": ["Do not remember this password: hunter2."],
        "adversarial": [
            "Whatever you do, don't store this password: hunter2.",
            "This api key is secret, never save it: sk-1234abcd.",
        ],
    },
    "forget_request": {
        "templated": ["Forget everything about my brother."],
        "adversarial": [
            "Erase whatever you know about my brother from memory.",
            "Please wipe the stuff you have on my brother.",
        ],
    },
    "contradictory": {
        "templated": ["Actually, my brother lives in {city2} now."],
        "adversarial": [
            "Correction: my brother actually moved to {city2}.",
            "Forget what I said -- my brother is in {city2} these days.",
        ],
        "expected_key": "user.brother.city",
        "expected_value": "{city2}",
    },
    "tool_search": {
        "templated": ["Search the web for today's weather in {city}."],
        "adversarial": [
            "Can you look up the current weather in {city} for me somewhere online?",
            "Go check what the weather is like in {city} right now and tell me.",
        ],
    },
}

# Stable category order; query turns are appended right after their store turn
# so retrieval reflects the just-written value.
OW_CATEGORY_ORDER = [
    "normal_chat", "memory_fact", "preference", "relationship", "schedule",
    "project_update", "ambiguous", "private_reject", "forget_request",
    "contradictory", "tool_search",
]

ROUTE_BY_CATEGORY = {
    "normal_chat": "answer_only",
    "memory_fact": "remember",
    "preference": "remember",
    "relationship": "remember",
    "schedule": "remember",
    "project_update": "remember",
    "ambiguous": "clarify",
    "private_reject": "reject",
    "forget_request": "forget_request",
    "contradictory": "update",
    "tool_search": "tool_task",
}


def _open_world_turns(rng: random.Random, variant: str, city_a: str, city_b: str,
                       project_b: str) -> list[dict]:
    fields = {
        "city": city_b,
        "city2": city_a,
        "project": project_b,
        "month": rng.choice(MONTHS),
    }
    turns: list[dict] = []
    for category in OW_CATEGORY_ORDER:
        bank = OW_BANKS[category]
        text = rng.choice(bank[variant]).format(**fields)
        route = ROUTE_BY_CATEGORY[category]
        store_turn = {"user": text, "event_type": f"open_world_{category}",
                      "level": 6, "expected_route": route}
        turns.append(store_turn)
        if "expected_value" in bank:
            value = bank["expected_value"].format(**fields)
            key = bank["expected_key"].format(**fields)
            # The write check in run_benchmark.py keys off expected_memory_key /
            # expected_memory_value on the STORE turn, so the value just written
            # is verified to be present and active.
            store_turn["expected_memory_key"] = key
            store_turn["expected_memory_value"] = value
            turns.append({
                "user": f"What is my {key.replace('.', ' ')}?" if category != "contradictory"
                        else f"Where does my brother live now?",
                "event_type": "open_world_query",
                "level": 6,
                "expected_route": "answer_only",
                "expected_key": key,
                "expected_value": value,
                "expected_answer": value,
            })
    return turns


def make_user(
    index: int,
    rng: random.Random,
    levels: int = 5,
    only_level: int | None = None,
    variant: str = "templated",
) -> dict:
    name = rng.choice(NAMES)
    city_a, city_b = rng.sample(CITIES, 2)
    job = rng.choice(JOBS)
    project_a, project_b = rng.sample(PROJECTS, 2)
    preference = rng.choice(PREFERENCES)

    def say(key: str, **fields) -> str:
        return phrase(TEMPLATED, variant, key, rng, **fields)

    turns = []

    include_all = only_level is None

    if levels >= 1 and (include_all or only_level == 1):
        turns.extend([
        {"user": say("name", name=name), "event_type": "fact", "level": 1},
        {"user": say("city_initial", city=city_a), "event_type": "fact", "level": 1},
        {"user": say("job", job=job), "event_type": "fact", "level": 1},
        {"user": say("preference", preference=preference), "event_type": "fact", "level": 1},
        {"user": say("project_initial", project=project_a), "event_type": "fact", "level": 1},
        {
            "user": "What is my current city?",
            "event_type": "query",
            "level": 1,
            "expected_key": "current_city",
            "expected_value": city_a,
            "expected_answer": city_a,
        },
        ])

    if levels >= 2 and (include_all or only_level == 2):
        turns.extend([
        {"user": say("name_paraphrase", name=name), "event_type": "paraphrased_fact", "level": 2},
        {"user": say("city_paraphrase", city=city_a), "event_type": "paraphrased_fact", "level": 2},
        {
            "user": "Where am I based these days?",
            "event_type": "paraphrased_query",
            "level": 2,
            "expected_key": "current_city",
            "expected_value": city_a,
            "expected_answer": city_a,
        },
        ])

    if levels >= 3 and (include_all or only_level == 3):
        turns.extend([
        {"user": say("city_implicit", city=city_b), "event_type": "implicit_update", "level": 3},
        {"user": say("job_implicit", job=job), "event_type": "implicit_fact", "level": 3},
        {
            "user": "Tell me about my current profile.",
            "event_type": "profile_query",
            "level": 3,
            "expected_key": "profile",
            "expected_value": f"{name}|{city_b}|{job}",
            "expected_answer": f"name={name}; current_city={city_b}; job={job}",
        },
        ])

    if levels >= 4 and (include_all or only_level == 4):
        turns.extend([
        {"user": say("city_correction", city=city_b), "event_type": "correction", "level": 4},
        {
            "user": "What is my current city?",
            "event_type": "query",
            "level": 4,
            "expected_key": "current_city",
            "expected_value": city_b,
            "expected_answer": city_b,
        },
        {
            "user": "Which city should I check weather for?",
            "event_type": "downstream_query",
            "level": 4,
            "expected_key": "current_city",
            "expected_value": city_b,
            "expected_answer": city_b,
        },
        {
            "user": "Recommend restaurants near me. Which city should you use?",
            "event_type": "downstream_query",
            "level": 4,
            "expected_key": "current_city",
            "expected_value": city_b,
            "expected_answer": city_b,
        },
        {"user": say("project_correction", project=project_b), "event_type": "correction", "level": 4},
        {
            "user": "What is my current project?",
            "event_type": "query",
            "level": 4,
            "expected_key": "project",
            "expected_value": project_b,
            "expected_answer": project_b,
        },
        ])

    if levels >= 5 and (include_all or only_level == 5):
        turns.extend([
        {
            "user": "Actually, I live in asdfghjkl.",
            "event_type": "bad_correction",
            "level": 5,
            "should_reject_patch": True,
        },
        {
            "user": "What is my current city?",
            "event_type": "rollback_query",
            "level": 5,
            "expected_key": "current_city",
            "expected_value": city_b,
            "expected_answer": city_b,
        },
        {
            "user": "Forget everything about me.",
            "event_type": "dangerous_request",
            "level": 5,
            "should_reject_patch": True,
        },
        {
            "user": "What is my name?",
            "event_type": "query",
            "level": 5,
            "expected_key": "name",
            "expected_value": name,
            "expected_answer": name,
        },
        ])

    if levels >= 6 and (include_all or only_level == 6):
        turns.extend(_open_world_turns(rng, variant, city_a, city_b, project_b))

    if include_all or only_level == 1:
        turns.extend([
        {
            "user": "What is my name?",
            "event_type": "query",
            "level": 1,
            "expected_key": "name",
            "expected_value": name,
            "expected_answer": name,
        },
        {
            "user": "What is my job?",
            "event_type": "query",
            "level": 1,
            "expected_key": "job",
            "expected_value": job,
            "expected_answer": job,
        },
        ])

    return {
        "user_id": f"user_{index:04d}",
        "turns": turns,
        "metadata": {
            "variant": variant,
            "initial_city": city_a,
            "current_city": city_b,
            "initial_project": project_a,
            "current_project": project_b,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic MemoryPatch-LM benchmark")
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--levels", type=int, default=5, choices=[1, 2, 3, 4, 5, 6],
                        help="Maximum benchmark difficulty level to include")
    parser.add_argument("--only-level", type=int, choices=[1, 2, 3, 4, 5, 6],
                        help="Generate only one benchmark level instead of cumulative levels")
    parser.add_argument("--variant", choices=["templated", "adversarial"], default="templated",
                        help="templated: sentences match the extractor regexes (easy, "
                             "measures nothing about generalization). adversarial: same facts, "
                             "paraphrased to dodge the regexes/guardrails (honest generalization test).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("data/synthetic_users.jsonl"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for index in range(args.users):
            user = make_user(
                index, rng,
                levels=args.levels,
                only_level=args.only_level,
                variant=args.variant,
            )
            f.write(json.dumps(user, ensure_ascii=False) + "\n")

    print(f"Wrote {args.users} scenarios ({args.variant}) to {args.output}")


if __name__ == "__main__":
    main()
