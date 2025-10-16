"""CrewAI-powered orchestration for the lead generation pipeline."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Optional

from crewai import Agent, Crew, Process, Task
from crewai_tools import BaseTool
from sqlalchemy.orm import Session

from .pipeline import DataExtractor, Persister, QueryGenerator, SearchCollector, SearchQuery
from .programmable_search import ProgrammableSearch
from .schemas import SearchRequest


@dataclass
class PipelineState:
    """Shared state across Crew tasks."""

    queries: list[SearchQuery] = field(default_factory=list)
    search_results: list[dict[str, Any]] = field(default_factory=list)
    enriched_results: list[dict[str, Any]] = field(default_factory=list)
    leads: list[Any] = field(default_factory=list)


class GenerateQueriesTool(BaseTool):
    """Tool responsible for generating search queries via QueryGenerator."""

    name: str = "generate_queries"
    description: str = (
        "Gera consultas especializadas para encontrar leads de acordo com o pedido atual."
    )

    def __init__(
        self,
        state: PipelineState,
        request: SearchRequest,
        gemini_api_key: Optional[str],
    ) -> None:
        super().__init__()
        self.state = state
        self.request = request
        self.gemini_api_key = gemini_api_key

    def _run(self, *args: Any, **kwargs: Any) -> str:
        queries = self.execute()
        payload = [{"text": query.text, "source": query.source} for query in queries]
        return json.dumps(payload, ensure_ascii=False)

    async def _arun(self, *args: Any, **kwargs: Any) -> str:
        return self._run(*args, **kwargs)

    def execute(self) -> list[SearchQuery]:
        generator = QueryGenerator(self.gemini_api_key)
        queries = generator.generate_queries(self.request)
        self.state.queries = queries
        return queries


class CollectResultsTool(BaseTool):
    """Tool that collects search results using the Programmable Search API."""

    name: str = "collect_search_results"
    description: str = "Executa pesquisas e coleta resultados relevantes para prospecção."

    def __init__(
        self,
        state: PipelineState,
        programmable_search: ProgrammableSearch,
        max_results: int,
    ) -> None:
        super().__init__()
        self.state = state
        self.programmable_search = programmable_search
        self.max_results = max_results

    def _run(self, *args: Any, **kwargs: Any) -> str:
        results = self.execute()
        return json.dumps({"results": len(results)}, ensure_ascii=False)

    async def _arun(self, *args: Any, **kwargs: Any) -> str:
        return self._run(*args, **kwargs)

    def execute(self) -> list[dict[str, Any]]:
        collector = SearchCollector(self.programmable_search)
        results = collector.collect(self.state.queries, max_results=self.max_results)
        self.state.search_results = results
        return results


class DataExtractorTool(BaseTool):
    """Tool that enriches collected URLs extracting contact data."""

    name: str = "extract_contact_data"
    description: str = "Faz scraping dos resultados coletados para obter dados de contato."

    def __init__(self, state: PipelineState) -> None:
        super().__init__()
        self.state = state

    def _run(self, *args: Any, **kwargs: Any) -> str:
        enriched = asyncio.run(self.execute())
        return json.dumps({"enriched": len(enriched)}, ensure_ascii=False)

    async def _arun(self, *args: Any, **kwargs: Any) -> str:
        enriched = await self.execute()
        return json.dumps({"enriched": len(enriched)}, ensure_ascii=False)

    async def execute(self) -> list[dict[str, Any]]:
        extractor = DataExtractor()
        enriched = await extractor.enrich(self.state.search_results)
        self.state.enriched_results = enriched
        return enriched


class PersistLeadsTool(BaseTool):
    """Tool that persists enriched leads into the database."""

    name: str = "persist_leads"
    description: str = "Grava leads enriquecidos na base de dados."

    def __init__(
        self,
        state: PipelineState,
        session: Session,
        request: SearchRequest,
    ) -> None:
        super().__init__()
        self.state = state
        self.session = session
        self.request = request

    def _run(self, *args: Any, **kwargs: Any) -> str:
        leads = self.execute()
        return json.dumps({"persisted": len(leads)}, ensure_ascii=False)

    async def _arun(self, *args: Any, **kwargs: Any) -> str:
        return self._run(*args, **kwargs)

    def execute(self) -> list[Any]:
        persister = Persister(self.session)
        leads = persister.persist(self.state.enriched_results, self.request)
        self.state.leads = leads
        return leads


class CrewLeadPipeline:
    """Pipeline that wires existing components through CrewAI agents."""

    def __init__(
        self,
        request: SearchRequest,
        session: Session,
        gemini_api_key: Optional[str],
        programmable_search: Optional[ProgrammableSearch] = None,
    ) -> None:
        self.state = PipelineState()
        self.request = request
        self.session = session
        self.gemini_api_key = gemini_api_key
        self.programmable_search = programmable_search or ProgrammableSearch()

        self.generate_tool = GenerateQueriesTool(
            state=self.state,
            request=request,
            gemini_api_key=gemini_api_key,
        )
        self.collect_tool = CollectResultsTool(
            state=self.state,
            programmable_search=self.programmable_search,
            max_results=request.max_results,
        )
        self.extract_tool = DataExtractorTool(state=self.state)
        self.persist_tool = PersistLeadsTool(
            state=self.state,
            session=session,
            request=request,
        )

        self.query_agent = Agent(
            role="Gerador de Consultas",
            goal="Produzir buscas relevantes para captar leads qualificados.",
            backstory=(
                "Especialista em marketing com experiência em identificar palavras-chave "
                "de alto desempenho para prospecção B2B."
            ),
            tools=[self.generate_tool],
            allow_delegation=False,
            verbose=False,
        )

        self.collector_agent = Agent(
            role="Coletor de Resultados",
            goal="Buscar fontes confiáveis e diversificadas para contatos.",
            backstory=(
                "Profissional meticuloso que conhece filtros de pesquisa avançados e "
                "analisa rapidamente resultados para remover duplicidades."
            ),
            tools=[self.collect_tool],
            allow_delegation=False,
            verbose=False,
        )

        self.extractor_agent = Agent(
            role="Extrator de Dados",
            goal="Obter informações de contato confiáveis a partir de páginas públicas.",
            backstory=(
                "Engenheiro de dados com prática em scraping ético e higienização de "
                "dados de contato."
            ),
            tools=[self.extract_tool],
            allow_delegation=False,
            verbose=False,
        )

        self.persist_agent = Agent(
            role="Persistência",
            goal="Organizar e gravar leads sem duplicidade mantendo dados completos.",
            backstory=(
                "Analista de dados que garante a integridade de cadastros comerciais e "
                "sabe priorizar leads de acordo com critérios de contato."
            ),
            tools=[self.persist_tool],
            allow_delegation=False,
            verbose=False,
        )

        self.tasks = [
            Task(
                description="Gerar consultas de pesquisa para o objetivo informado pelo usuário.",
                agent=self.query_agent,
                expected_output="Lista de consultas anotadas com seus tipos de fonte.",
            ),
            Task(
                description="Coletar resultados relevantes priorizando diversidade de fontes.",
                agent=self.collector_agent,
                expected_output="Resumo da quantidade de resultados coletados.",
            ),
            Task(
                description="Extrair dados de contato válidos a partir das páginas coletadas.",
                agent=self.extractor_agent,
                expected_output="Número de leads enriquecidos com emails, telefones e sites.",
            ),
            Task(
                description="Persistir os leads enriquecidos na base de dados do LeadFinder.",
                agent=self.persist_agent,
                expected_output="Total de leads gravados e atualizados.",
            ),
        ]

        self.crew = Crew(
            agents=[
                self.query_agent,
                self.collector_agent,
                self.extractor_agent,
                self.persist_agent,
            ],
            tasks=self.tasks,
            process=Process.sequential,
            verbose=False,
        )

    async def run(self) -> list[Any]:
        """Execute all tools sequentially to produce leads."""
        self.generate_tool.execute()
        if not self.state.queries:
            return []

        self.collect_tool.execute()
        if not self.state.search_results:
            return []

        await self.extract_tool.execute()
        if not self.state.enriched_results:
            return []

        leads = self.persist_tool.execute()
        return leads


async def run_pipeline_with_crew(
    request: SearchRequest,
    session: Session,
    gemini_api_key: Optional[str],
    programmable_search: Optional[ProgrammableSearch] = None,
) -> list[Any]:
    """Public helper mirroring the classic pipeline signature."""

    pipeline = CrewLeadPipeline(
        request=request,
        session=session,
        gemini_api_key=gemini_api_key,
        programmable_search=programmable_search,
    )
    leads = await pipeline.run()
    return leads
