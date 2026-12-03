"""
Software Factory — Universal Product Intake & Multi-Product Registration Engine.

Registers any software project (greenfield, brownfield, legacy, production, migration,
recovery, or integration) as an independent, product-agnostic engineering workspace without
inheriting Integral Market or any other product's business logic.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

INTAKE_MODES = {
    "GREENFIELD": {
        "description": "New software product with no existing implementation.",
        "recommended_entry_stage": "STAGE_0_IDEA",
        "initial_production_lines": ["product-discovery", "architecture", "testing-qa", "security-engineering"],
    },
    "BROWNFIELD": {
        "description": "Existing codebase under active development.",
        "recommended_entry_stage": "STAGE_5_ACTIVE_DEVELOPMENT",
        "initial_production_lines": ["architecture", "backend-engineering", "frontend-engineering", "testing-qa"],
    },
    "LEGACY": {
        "description": "Older application requiring maintenance, modernization, or architectural restructuring.",
        "recommended_entry_stage": "STAGE_13_MODERNIZATION_OR_RETIREMENT",
        "initial_production_lines": ["modernization-refactoring", "architecture", "testing-qa", "security-engineering"],
    },
    "PRODUCTION": {
        "description": "Deployed production system requiring reliability engineering, scaling, or iterative delivery.",
        "recommended_entry_stage": "STAGE_11_OPERATIONS_AND_MONITORING",
        "initial_production_lines": ["maintenance-continuous", "infrastructure-devops", "security-engineering", "testing-qa"],
    },
    "MIGRATION": {
        "description": "Product migrating frameworks, languages, databases, cloud platforms, or architecture.",
        "recommended_entry_stage": "STAGE_3_ARCHITECTURE_AND_DESIGN",
        "initial_production_lines": ["architecture", "modernization-refactoring", "database-data-engineering", "testing-qa"],
    },
    "RECOVERY": {
        "description": "Incomplete, abandoned, unstable, or poorly documented project requiring forensic recovery.",
        "recommended_entry_stage": "STAGE_1_DISCOVERY",
        "initial_production_lines": ["product-discovery", "modernization-refactoring", "architecture", "security-engineering", "testing-qa"],
    },
    "INTEGRATION": {
        "description": "Existing product integrating with external APIs, platforms, services, or infrastructure.",
        "recommended_entry_stage": "STAGE_6_INTEGRATION",
        "initial_production_lines": ["architecture", "backend-engineering", "testing-qa", "security-engineering"],
    },
}


@dataclass
class ProductRegistration:
    product_id: str
    product_name: str
    description: str
    category: str
    owner: str
    intake_mode: str
    repository_path: str
    git_provider: str = "git"
    git_remote: str = ""
    current_stage: str = "STAGE_1_DISCOVERY"
    existing_stack: List[str] = field(default_factory=list)
    target_stack: List[str] = field(default_factory=list)
    objectives: List[str] = field(default_factory=list)
    functional_requirements: List[str] = field(default_factory=list)
    non_functional_requirements: List[str] = field(default_factory=list)
    architecture_constraints: List[str] = field(default_factory=list)
    security_requirements: List[str] = field(default_factory=list)
    deployment_environment: str = "unspecified"
    existing_documentation: List[str] = field(default_factory=list)
    existing_testing: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    delivery_expectations: str = "incremental_verified_delivery"
    operational_requirements: List[str] = field(default_factory=list)
    risk_tier: str = "MEDIUM"
    recommended_production_lines: List[str] = field(default_factory=list)
    memory_namespace: str = ""
    registered_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ProductIntakeEngine:
    """Universal product intake, stack discovery, and isolated product registry."""

    def __init__(self, registry_dir: Optional[Path] = None):
        if registry_dir is None:
            registry_dir = Path(__file__).resolve().parent.parent / "projects" / "registered"
        self.registry_dir = Path(registry_dir)
        self.registry_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _slugify(name: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        return slug or "product"

    @staticmethod
    def detect_repository_signals(repo_path: Path) -> Dict[str, Any]:
        """Inspects a real directory to auto-detect stack, docs, tests, and git provider."""
        signals: Dict[str, Any] = {
            "exists": repo_path.exists(),
            "detected_stack": [],
            "detected_docs": [],
            "detected_tests": [],
            "git_remote": "",
            "git_provider": "local",
        }
        if not repo_path.exists():
            return signals

        stack_markers = [
            ("package.json", "Node.js/JavaScript"),
            ("tsconfig.json", "TypeScript"),
            ("pyproject.toml", "Python"),
            ("requirements.txt", "Python"),
            ("Cargo.toml", "Rust"),
            ("go.mod", "Go"),
            ("pom.xml", "Java/Maven"),
            ("build.gradle", "Java/Gradle"),
            ("Dockerfile", "Docker"),
            ("docker-compose.yml", "Docker Compose"),
            ("k8s", "Kubernetes"),
            ("alembic.ini", "Alembic/SQL"),
            ("prisma", "Prisma"),
            ("wrangler.toml", "Cloudflare Workers/Pages"),
        ]
        seen = set()
        for rel, label in stack_markers:
            if (repo_path / rel).exists() or any(repo_path.glob(f"*/{rel}")):
                if label not in seen:
                    seen.add(label)
                    signals["detected_stack"].append(label)

        for doc in ("README.md", "ARCHITECTURE.md", "CONTRIBUTING.md", "docs"):
            if (repo_path / doc).exists():
                signals["detected_docs"].append(doc)

        for tst in ("tests", "test", "e2e", "pytest.ini", "vitest.config.ts", "jest.config.js"):
            if (repo_path / tst).exists():
                signals["detected_tests"].append(tst)

        try:
            remote = subprocess.check_output(
                ["git", "-C", str(repo_path), "remote", "get-url", "origin"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            signals["git_remote"] = remote
            if "github.com" in remote:
                signals["git_provider"] = "github"
            elif "gitlab" in remote:
                signals["git_provider"] = "gitlab"
            elif "bitbucket" in remote:
                signals["git_provider"] = "bitbucket"
            else:
                signals["git_provider"] = "git"
        except Exception:
            pass

        return signals

    def register_product(
        self,
        product_name: str,
        description: str,
        category: str,
        owner: str,
        intake_mode: str,
        repository_path: str,
        product_id: Optional[str] = None,
        target_stack: Optional[List[str]] = None,
        objectives: Optional[List[str]] = None,
        functional_requirements: Optional[List[str]] = None,
        non_functional_requirements: Optional[List[str]] = None,
        architecture_constraints: Optional[List[str]] = None,
        security_requirements: Optional[List[str]] = None,
        deployment_environment: str = "unspecified",
        risk_tier: str = "MEDIUM",
        operational_requirements: Optional[List[str]] = None,
    ) -> ProductRegistration:
        mode = intake_mode.upper()
        if mode not in INTAKE_MODES:
            raise ValueError(f"Unsupported intake_mode '{intake_mode}'. Allowed: {sorted(INTAKE_MODES)}")

        pid = product_id or self._slugify(product_name)
        repo = Path(repository_path)
        signals = self.detect_repository_signals(repo)
        mode_meta = INTAKE_MODES[mode]

        lines = list(mode_meta["initial_production_lines"])
        stack = list(signals["detected_stack"])
        if any(s in stack for s in ("Alembic/SQL", "Prisma")) and "database-data-engineering" not in lines:
            lines.append("database-data-engineering")
        if any(s in stack for s in ("Docker", "Docker Compose", "Kubernetes")) and "infrastructure-devops" not in lines:
            lines.append("infrastructure-devops")
        if category.lower() in ("ai-application", "ai", "ml", "data-platform") and "ai-ml-engineering" not in lines:
            lines.append("ai-ml-engineering")

        reg = ProductRegistration(
            product_id=pid,
            product_name=product_name.strip(),
            description=description.strip(),
            category=category.strip(),
            owner=owner.strip(),
            intake_mode=mode,
            repository_path=str(repo),
            git_provider=signals["git_provider"],
            git_remote=signals["git_remote"],
            current_stage=mode_meta["recommended_entry_stage"],
            existing_stack=stack,
            target_stack=list(target_stack or stack),
            objectives=list(objectives or []),
            functional_requirements=list(functional_requirements or []),
            non_functional_requirements=list(non_functional_requirements or []),
            architecture_constraints=list(architecture_constraints or []),
            security_requirements=list(security_requirements or []),
            deployment_environment=deployment_environment,
            existing_documentation=signals["detected_docs"],
            existing_testing=signals["detected_tests"],
            risk_tier=risk_tier.upper(),
            operational_requirements=list(operational_requirements or []),
            recommended_production_lines=lines,
            memory_namespace=f"PRODUCT:{pid}",
        )

        product_dir = self.registry_dir / pid
        product_dir.mkdir(parents=True, exist_ok=True)
        with open(product_dir / "product.yaml", "w", encoding="utf-8") as f:
            yaml.safe_dump(reg.to_dict(), f, sort_keys=False)

        return reg

    def get_product(self, product_id: str) -> Dict[str, Any]:
        pfile = self.registry_dir / product_id / "product.yaml"
        if not pfile.exists():
            raise KeyError(f"Registered product '{product_id}' not found.")
        with open(pfile, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def list_products(self) -> List[Dict[str, Any]]:
        products = []
        for pfile in sorted(self.registry_dir.glob("*/product.yaml")):
            with open(pfile, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict):
                    products.append(data)
        return products
