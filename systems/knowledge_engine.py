from __future__ import annotations
import re

class KnowledgeEngine:
    def __init__(self):
        self.dictionary = {
            "algorithm": "An algorithm is a step-by-step procedure for solving a problem or transforming input into output.",
            "api": "An API is an application programming interface: a defined way for software systems to exchange requests, data, and responses.",
            "cache": "A cache stores data closer to where it is used so repeated access is faster.",
            "database": "A database is a structured system for storing, retrieving, and managing data.",
            "dictionary": "In computing, a dictionary is a key-value data structure used to map one value to another.",
            "function": "A function is a reusable block of logic that accepts input, performs work, and may return output.",
            "machine learning": "Machine learning is a set of techniques that let systems improve behavior from data patterns rather than only fixed hand-written rules.",
            "network": "A network is a connected system of devices or processes that exchange data.",
            "oop": "Object-oriented programming organizes code around objects that combine state and behavior.",
            "python": "Python is a general-purpose programming language known for readability, strong libraries, and rapid development.",
            "repository": "A repository is a versioned collection of project files, history, and collaboration metadata.",
            "skill tree": "A skill tree is a progression system where upgrades unlock or improve capabilities over time.",
            "wiki": "A wiki is a collaboratively edited knowledge base organized into linked pages.",
        }
        self.encyclopedia = {
            "wikipedia": "Wikipedia is a large collaboratively edited encyclopedia. In this build, the node can answer with local knowledge scaffolds but does not perform a live web fetch on its own.",
            "github": "GitHub is a software hosting and collaboration platform centered on repositories, version control, issues, pull requests, and automation.",
            "tkinter": "Tkinter is Python's standard GUI toolkit for desktop applications.",
            "customtkinter": "CustomTkinter is a modern theming layer built on top of Tkinter to create cleaner desktop interfaces.",
            "stock market": "A stock market lets participants buy and sell equity claims in companies. Prices move as expectations, liquidity, and risk change over time.",
            "inventory system": "An inventory system tracks item ownership, quantities, slots, equipped state, and usage rules.",
            "procedural generation": "Procedural generation creates content from rules and random seeds instead of hand-authoring every result.",
            "rpg": "An RPG is a role-playing game built around progression, choice, stats, equipment, and narrative consequence.",
            "browser extension": "A browser extension is an add-on that can augment browser behavior, UI, or page interaction through a packaged script and permissions model.",
            "friend code": "A friend code is a persistent identifier used to link one node or player profile to another.",
        }

    def answer(self, query: str):
        q=(query or "").strip().lower()
        if not q:
            return ""
        if q.startswith("/define "):
            q=q[8:].strip()
        if q.startswith("/wiki "):
            q=q[6:].strip()

        if q in self.dictionary:
            return f"{q.title()}: {self.dictionary[q]}"
        if q in self.encyclopedia:
            return f"{q.title()}: {self.encyclopedia[q]}"

        for key,val in self.dictionary.items():
            if re.search(rf"\b{re.escape(key)}\b", q):
                return f"{key.title()}: {val}"
        for key,val in self.encyclopedia.items():
            if re.search(rf"\b{re.escape(key)}\b", q):
                return f"{key.title()}: {val}"

        if q.startswith("what is "):
            term=q[8:].strip(" ?.")
            return self.answer(term)
        if q.startswith("define "):
            term=q[7:].strip(" ?.")
            return self.answer(term)
        return ""

    def summary(self):
        return "Local knowledge packs online: dictionary, software, programming, UI, repository, and RPG glossary."
