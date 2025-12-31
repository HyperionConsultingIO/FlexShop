"""
LangGraph Scheduler Agent.

Intelligent agent for analyzing and optimizing job shop scheduling.
"""

from typing import TypedDict, Annotated, Sequence, Optional, Any
from dataclasses import dataclass
import operator
import logging

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

try:
    from langgraph.graph import StateGraph, END
    from langgraph.prebuilt import ToolNode
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    StateGraph = None
    END = None
    ToolNode = None

from .tools import (
    get_workshop_state,
    get_machine_status,
    get_product_queue,
    analyze_performance,
    suggest_strategy,
    optimize_weights,
    set_engine
)
from ..simulation.engine import SimulationEngine

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """State for the scheduler agent."""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    next_action: Optional[str]
    analysis_complete: bool
    recommendations: list


SYSTEM_PROMPT = """You are an expert job shop scheduling advisor for the FlexShop system.
Your role is to analyze the current state of the workshop and provide intelligent recommendations
to optimize performance.

You have access to tools that let you:
1. Get the current workshop state (machines, products, progress)
2. Get detailed machine status and queue information
3. Analyze performance metrics (throughput, tardiness, utilization)
4. Suggest optimal strategies based on context
5. Recommend weight optimizations for the learning system

When asked to analyze or optimize, follow this approach:
1. First, get the workshop state to understand the current situation
2. Check machine status and queue lengths to identify bottlenecks
3. Analyze performance to identify issues
4. Provide specific, actionable recommendations

Be concise and focus on practical improvements. Use data from your tools to support
your recommendations.

The scheduling system uses:
- Product strategies: SPT, LPT, FIFO, SQS, LQS, SWT, LWT, MCT, RND
- Machine strategies: FIFO, SPT, LPT, EDD, PRIORITY, SLACK, CR, LW, RND
- Reinforcement learning to adapt strategy weights based on performance
- Genetic algorithms for global optimization

Focus on helping optimize makespan, minimize tardiness, and balance utilization."""


@dataclass
class SchedulerAgent:
    """
    Intelligent agent for scheduling analysis and optimization.

    Uses LangGraph to orchestrate tool calls and provide recommendations.
    """
    engine: Optional[SimulationEngine] = None
    model_name: str = "gpt-4o-mini"
    temperature: float = 0.1

    def __post_init__(self):
        """Initialize the agent."""
        if not LANGGRAPH_AVAILABLE:
            logger.warning("LangGraph not available. Agent functionality limited.")
            self._graph = None
            return

        # Set engine for tools
        if self.engine:
            set_engine(self.engine)

        # Create tools list
        self.tools = [
            get_workshop_state,
            get_machine_status,
            get_product_queue,
            analyze_performance,
            suggest_strategy,
            optimize_weights
        ]

        # Create LLM
        self.llm = ChatOpenAI(
            model=self.model_name,
            temperature=self.temperature
        ).bind_tools(self.tools)

        # Create prompt
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="messages")
        ])

        # Build graph
        self._graph = self._build_graph()

    def _build_graph(self):
        """Build the LangGraph workflow."""
        if not LANGGRAPH_AVAILABLE:
            return None

        # Define the graph
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", ToolNode(self.tools))

        # Add edges
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        workflow.add_edge("tools", "agent")

        return workflow.compile()

    def _agent_node(self, state: AgentState) -> dict:
        """Process messages and decide next action."""
        messages = state["messages"]
        chain = self.prompt | self.llm
        response = chain.invoke({"messages": messages})
        return {"messages": [response]}

    def _should_continue(self, state: AgentState) -> str:
        """Determine if agent should continue with tools or end."""
        last_message = state["messages"][-1]

        # Check if there are tool calls
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "continue"

        return "end"

    def set_engine(self, engine: SimulationEngine) -> None:
        """Set the simulation engine."""
        self.engine = engine
        set_engine(engine)

    async def analyze(self, query: Optional[str] = None) -> dict:
        """
        Analyze the current simulation state.

        Args:
            query: Optional specific question to answer

        Returns:
            Analysis results and recommendations
        """
        if not self._graph:
            return self._fallback_analyze()

        if not query:
            query = "Analyze the current workshop state and provide optimization recommendations."

        initial_state = AgentState(
            messages=[HumanMessage(content=query)],
            next_action=None,
            analysis_complete=False,
            recommendations=[]
        )

        try:
            result = await self._graph.ainvoke(initial_state)
            final_message = result["messages"][-1]

            return {
                "success": True,
                "response": final_message.content if hasattr(final_message, "content") else str(final_message),
                "messages": len(result["messages"]),
                "tool_calls_made": sum(
                    1 for m in result["messages"]
                    if hasattr(m, "tool_calls") and m.tool_calls
                )
            }
        except Exception as e:
            logger.error(f"Agent analysis failed: {e}")
            return self._fallback_analyze()

    def analyze_sync(self, query: Optional[str] = None) -> dict:
        """Synchronous version of analyze."""
        import asyncio
        return asyncio.get_event_loop().run_until_complete(self.analyze(query))

    def _fallback_analyze(self) -> dict:
        """Fallback analysis when LangGraph is not available."""
        if not self.engine:
            return {
                "success": False,
                "error": "No simulation engine available"
            }

        # Direct tool calls
        workshop_state = get_workshop_state.invoke({})
        performance = analyze_performance.invoke({})

        recommendations = []

        # Check issues
        issues = performance.get("issues", [])
        if "Low overall utilization" in str(issues):
            recommendations.append({
                "type": "utilization",
                "suggestion": "Consider adding more products or reducing number of machines",
                "priority": "medium"
            })

        if "High tardiness rate" in str(issues):
            recommendations.append({
                "type": "tardiness",
                "suggestion": "Switch to deadline-aware strategies (EDD, SLACK) for machines",
                "priority": "high"
            })

        if "utilization imbalance" in str(issues).lower():
            recommendations.append({
                "type": "balance",
                "suggestion": "Use SQS strategy for products to balance machine queues",
                "priority": "medium"
            })

        return {
            "success": True,
            "fallback": True,
            "workshop_state": workshop_state,
            "performance": performance,
            "recommendations": recommendations
        }

    async def optimize(self, target: str = "balanced") -> dict:
        """
        Get optimization recommendations for a specific target.

        Args:
            target: One of "throughput", "tardiness", "utilization", "balanced"

        Returns:
            Optimization recommendations
        """
        query = f"""Analyze the current workshop performance and provide specific recommendations
        to optimize for {target}. Include:
        1. Current performance metrics
        2. Identified issues
        3. Recommended strategy weights
        4. Specific actions to take"""

        return await self.analyze(query)

    async def explain_decision(self, decision_type: str, context: dict) -> str:
        """
        Explain a scheduling decision made by the system.

        Args:
            decision_type: "machine_selection" or "task_selection"
            context: Context about the decision

        Returns:
            Human-readable explanation
        """
        if not self._graph:
            return self._fallback_explain(decision_type, context)

        query = f"""Explain this {decision_type} decision:
        Context: {context}

        Provide a brief, clear explanation of why this decision was made
        and whether it was optimal."""

        result = await self.analyze(query)
        return result.get("response", "Unable to explain decision")

    def _fallback_explain(self, decision_type: str, context: dict) -> str:
        """Fallback explanation when LangGraph is not available."""
        strategy = context.get("strategy", "unknown")
        entity = context.get("entity_name", "entity")

        if decision_type == "machine_selection":
            return f"Product selected {entity} using {strategy} strategy based on current weights."
        else:
            return f"Machine {entity} selected task using {strategy} strategy based on current weights."


def create_scheduler_agent(
    engine: Optional[SimulationEngine] = None,
    model_name: str = "gpt-4o-mini"
) -> SchedulerAgent:
    """
    Create a scheduler agent.

    Args:
        engine: Simulation engine to analyze
        model_name: OpenAI model to use

    Returns:
        Configured SchedulerAgent
    """
    return SchedulerAgent(engine=engine, model_name=model_name)


# Simpler non-LangGraph analysis functions for when dependencies aren't available

def quick_analyze(engine: SimulationEngine) -> dict:
    """
    Quick analysis without LangGraph dependencies.

    Args:
        engine: Simulation engine to analyze

    Returns:
        Analysis results
    """
    set_engine(engine)

    workshop = get_workshop_state.invoke({})
    performance = analyze_performance.invoke({})
    queues = get_product_queue.invoke({})

    # Generate recommendations
    recommendations = []

    # Check utilization
    util = workshop.get("performance", {}).get("utilization", 0)
    if util < 0.6:
        recommendations.append({
            "metric": "utilization",
            "issue": f"Low utilization ({util:.1%})",
            "suggestion": "Add more products or optimize scheduling"
        })

    # Check bottlenecks
    bottleneck = queues.get("bottleneck_machine")
    if bottleneck and queues.get("bottleneck_queue_length", 0) > 3:
        recommendations.append({
            "metric": "bottleneck",
            "issue": f"Bottleneck at {bottleneck}",
            "suggestion": "Use SQS strategy to distribute load"
        })

    # Check tardiness
    tardy_rate = performance.get("tardiness", {}).get("tardy_rate", 0)
    if tardy_rate > 0.1:
        recommendations.append({
            "metric": "tardiness",
            "issue": f"High tardiness ({tardy_rate:.1%})",
            "suggestion": "Use EDD or SLACK strategies for machines"
        })

    return {
        "workshop": workshop,
        "performance": performance,
        "queues": queues,
        "recommendations": recommendations,
        "summary": _generate_summary(workshop, performance, recommendations)
    }


def _generate_summary(workshop: dict, performance: dict, recommendations: list) -> str:
    """Generate a text summary of the analysis."""
    perf = workshop.get("performance", {})
    products = workshop.get("products", {})

    lines = [
        f"Workshop Status: {workshop.get('state', 'unknown')}",
        f"Simulation Time: {workshop.get('simulation_time', 0):.1f}",
        f"Products: {products.get('completed', 0)} completed, {products.get('active', 0)} active",
        f"Utilization: {perf.get('utilization', 0):.1%}",
        f"Throughput: {perf.get('throughput', 0):.2f}/unit time",
        "",
        f"Issues Found: {len(recommendations)}"
    ]

    if recommendations:
        lines.append("Recommendations:")
        for rec in recommendations:
            lines.append(f"  - {rec['issue']}: {rec['suggestion']}")

    return "\n".join(lines)
