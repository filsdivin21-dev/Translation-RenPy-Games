# Pilot sample game (invented content, safe to publish).
label start:
    e "Hello [player_name], welcome to the pilot."
    e "This line mentions Hana and must be preserved."
    menu:
        "Say hello":
            e "Hi there, nice to meet you."
        "Stay silent":
            e "..."
    e "This sentence is ambiguous and needs review."
    e _p("""Multi-line
paragraph that spans
several lines.""")