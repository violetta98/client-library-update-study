"""ictnlp/flexrag: rank two texts with the Voyage ranker of the project and its default settings."""
import os

from flexrag.ranker import VoyageRanker, VoyageRankerConfig

ranker = VoyageRanker(VoyageRankerConfig(api_key="x"))
ranker.client._params["base_url"] = os.environ["SERVICE_URL"] + "/v1"  # the project has no option for the address
print(ranker.rank("a", ["b", "c"]))
