"""Agent selector for SortSage multi-agent architecture"""


def select_material_agents(query: str) -> list[str]:
    """Select relevant material agents based on query content"""
    q_lower = query.lower()

    agents = {
        "plastic_agent": [
            "plastic",
            "bottle",
            "container",
            "jar",
            "yogurt",
            "milk",
            "detergent",
            "cap",
        ],
        "metal_agent": ["can", "metal", "aluminum", "steel", "tin", "foil", "beverage"],
        "organic_agent": ["food", "organic", "compost", "waste", "garden", "yard"],
        "general_agent": ["recycling", "sort", "bin", "waste"],
    }

    selected = []
    for agent, keywords in agents.items():
        if any(word in q_lower for word in keywords):
            selected.append(agent)

    return selected if selected else ["general_agent"]
