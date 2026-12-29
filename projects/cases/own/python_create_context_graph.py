"""neo4j-labs/create-context-graph: import the channels of a Slack workspace with the connector of the project."""
import os

from create_context_graph.connectors.slack_connector import SlackConnector

connector = SlackConnector()
connector.authenticate({"token": "x"})
connector._client.base_url = os.environ["SERVICE_URL"] + "/api/"  # the project has no option for the address
print(connector.fetch())
