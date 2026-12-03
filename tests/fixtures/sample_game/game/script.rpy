define e = Character("Eileen")
default player_name = "Alex"
default has_key = True

init python:

    def sample_title():
        return _("Sample Game")


label start:

    "Welcome to the sample game."

    e "Hello, [player_name]! This is a {b}test{/b}."

    e happy "A quote: \"hello\", a tag {color=#ff0000}in red{/color} and a break\non two lines."

    "An escaped brace: \{ and an escaped bracket: \[ and a percent: \%."

    $ renpy.notify(_("Saved"))

    menu:

        "What do you want to do?"

        "Say hello":
            e "Hello!"

        "Take the key" if has_key:
            jump end

        "Leave":
            jump end


label end:

    e "Goodbye, [player_name]."

    return
