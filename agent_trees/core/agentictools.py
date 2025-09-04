from agents import (
    AsyncOpenAI,
    Agent,
    Runner,
    OpenAIChatCompletionsModel,
    function_tool,
)

from tavily import TavilyClient

from agent_trees.core.config import config  # Import singleton instance
from agent_trees.core.logger import internal_logger as logger


def get_openai_client():
    """Factory for OpenAI client to ensure single initialization."""
    return AsyncOpenAI(base_url=config.base_url, api_key=config.api_key)


client = get_openai_client()


@function_tool
async def get_weather_forecast(location: str) -> str:
    forecast = (
        f"The weather in {location} is sunny with a high of 25°C and a low of 15°C."
    )
    logger.info("[TOOL CALL] get_weather_forecast -> %s", forecast)
    return forecast


@function_tool
async def web_search(query: str) -> str:
    """Search the web for current information using Tavily."""
    if not config.tavily_api_key:
        return "Web search unavailable - no API key configured."

    try:
        tavily_client = TavilyClient(api_key=config.tavily_api_key)
        response = tavily_client.search(query, max_results=3)

        results = []
        for result in response.get("results", []):
            title = result.get("title", "No title")
            content = result.get("content", "No content")[:200]
            url = result.get("url", "")
            results.append(f"**{title}**\n{content}...\nSource: {url}")

        search_summary = "\n\n".join(results) if results else "No results found."
        logger.info("[TOOL CALL] web_search(%s) -> %d results", query, len(results))
        return search_summary

    except Exception as e:
        logger.error("[TOOL CALL] web_search failed: %s", e)
        return f"Web search failed: {str(e)}"


spanish_agent = Agent(
    name="spanish_agent",
    instructions=(
        "You translate text into Spanish. "
        "If the user mentions weather or a location, call your weather tool to provide a forecast. "
        "Include the forecast in the Spanish response if relevant."
    ),
    tools=[get_weather_forecast],
)
spanish_agent.model = OpenAIChatCompletionsModel(
    model=config.spanish_model, openai_client=client
)

french_agent = Agent(
    name="french_agent",
    instructions="You translate text into French.",
)
french_agent.model = OpenAIChatCompletionsModel(
    model=config.french_model, openai_client=client
)

travel_agent = Agent(
    name="travel_agent",
    instructions="You are a travel agent. You provide travel itinerary.",
)
travel_agent.model = OpenAIChatCompletionsModel(
    model=config.travel_model, openai_client=client
)


@function_tool(name_override="get_travel_advise")
async def get_travel_advise(text: str) -> str:
    logger.info("[TOOL CALL] get_travel_advise (model=%s)", travel_agent.model.model)
    res = await Runner.run(travel_agent, text, session=None)
    return res.final_output


italian_agent = Agent(
    name="italian_agent",
    instructions=(
        "You translate text into Italian."
        "If the user mentions travel, call your get_travel_advise tool to provide a travel itinerary."
    ),
    tools=[get_travel_advise],
)
italian_agent.model = OpenAIChatCompletionsModel(
    model=config.italian_model, openai_client=client
)


@function_tool(
    description_override="Translate text to spanish OR provide weather forecast if needed."
)
async def translate_to_spanish(text: str) -> str:
    logger.info(
        "[TOOL CALL] translate_to_spanish (model=%s)", spanish_agent.model.model
    )
    res = await Runner.run(spanish_agent, text, session=None)
    return res.final_output


@function_tool(name_override="translate_to_french")
async def translate_to_french(text: str) -> str:
    logger.info("[TOOL CALL] translate_to_french (model=%s)", french_agent.model.model)
    res = await Runner.run(french_agent, text, session=None)
    return res.final_output


@function_tool(name_override="translate_to_italian")
async def translate_to_italian(text: str) -> str:
    logger.info(
        "[TOOL CALL] translate_to_italian (model=%s)", italian_agent.model.model
    )
    res = await Runner.run(italian_agent, text, session=None)
    return res.final_output


orchestrator_agent = Agent(
    name="orchestrator_agent",
    instructions=(
        "Use the tools to translate text into the requested languages and present a clean final response."
        "The translate_to_spanish tool can also provide weather forecasts if needed."
        "Use translate_to_italian tool to provide travel advise."
        "Use web_search for current information when necessary."
    ),
    tools=[translate_to_spanish, translate_to_french, translate_to_italian, web_search],
)
orchestrator_agent.model = OpenAIChatCompletionsModel(
    model=config.orchestrator_model, openai_client=client
)
