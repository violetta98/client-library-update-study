"""NPC-Worldwide/npcpy: search the web with the Exa provider of the project."""
import os

import exa_py

from npcpy.data.web import search_web

# The project has no option for the address: replace the default address of the library.
start = exa_py.Exa.__init__
start.__defaults__ = tuple(os.environ["SERVICE_URL"] if v == "https://api.exa.ai" else v for v in start.__defaults__)
print(search_web("a", provider="exa", api_key="x"))
