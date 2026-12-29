"""opensandbox-group/OpenSandbox: create one sandbox with the Kubernetes provider of the project."""
import json
import os
import tempfile

from opensandbox_server.api.schema import ImageSpec
from opensandbox_server.config import AppConfig, KubernetesRuntimeConfig, RuntimeConfig
from opensandbox_server.services.k8s.batchsandbox_provider import BatchSandboxProvider
from opensandbox_server.services.k8s.client import K8sClient

with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump({"apiVersion": "v1", "kind": "Config", "current-context": "a",
               "contexts": [{"name": "a", "context": {"cluster": "a", "user": "a"}}],
               "clusters": [{"name": "a", "cluster": {"server": os.environ["SERVICE_URL"]}}],
               "users": [{"name": "a", "user": {"token": "x"}}]}, f)
config = AppConfig(runtime=RuntimeConfig(type="kubernetes", execd_image="execd:1"), kubernetes=KubernetesRuntimeConfig(kubeconfig_path=f.name))
provider = BatchSandboxProvider(K8sClient(config.kubernetes), config)
print(provider.create_workload("a", "default", ImageSpec(uri="python:3.11"), ["sleep", "1"], {}, {"cpu": "1"}, {}, None, "execd:1"))
