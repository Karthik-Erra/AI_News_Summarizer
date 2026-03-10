from tavily import TavilyClient
from langchain_core.prompts import ChatPromptTemplate
from src.langgraphagenticai.state.state import State


class AINewsNode:

    def __init__(self, llm):
        """
        Initialize the AINewsNode with API keys for Tavily and Groq
        """
        self.tavily = TavilyClient()
        self.llm = llm

        # Used to capture steps / intermediate values
        self.state = {}

    def fetch_news(self, state: dict) -> dict:
        """
        Fetch AI News based on the specified frequency.
        """

        # Read user frequency
        frequency = state["messages"][0].content.lower()
        self.state["frequency"] = frequency

        time_range_map = {
            "daily": "d",
            "weekly": "w",
            "monthly": "m",
            "year": "y"
        }

        days_map = {
            "daily": 1,
            "weekly": 7,
            "monthly": 30,
            "year": 366
        }

        # Validate frequency
        if frequency not in time_range_map:
            frequency = "daily"

        # Tavily search
        response = self.tavily.search(
            query="Top Artificial Intelligence (AI) technology news India and globally",
            topic="news",
            time_range=time_range_map[frequency],
            include_answer="advanced",
            # include_raw_content=True, # would result in conext window overflow
            max_results=15,
            days=days_map[frequency]
            # include_domains=["techcrunch.com", "venturebeat.com"]
        )

        # Extract results
        state["news_data"] = response.get("results", [])

        # Save internally
        self.state["news_data"] = state["news_data"]

        return state
    
    def summarize_news(self,state:State) -> dict:
        """
        Summarize the fetched news using an LLM

        Args:
            state (dict): The state dictionary containing 'news_data

        Returns:
            dict: updated state with 'summary' key containing the summarized news
        """

        news_item = self.state['news_data']

        promt_template = ChatPromptTemplate.from_messages([
                                        (
                                        "system",
                                        """
                                        You are an AI news editor.

                                        Summarize the following AI news articles.

                                        Rules:
                                        - Group by date
                                        - Keep only the most important AI news
                                        - Remove duplicate news
                                        - Write concise summaries (1–2 sentences)
                                        - Include the source link

                                        Format:

                                        ### YYYY-MM-DD
                                        - Summary sentence ([Source](URL))
                                        """
                                        ),
                                        ("user","Articles:\n{articles}")
                                        ])

        articles_str = "\n\n".join([
                                f"""
                                Title: {item.get('title','')}
                                Content: {item.get('content','')}
                                URL: {item.get('url','')}
                                Date: {item.get('published_date','')}
                                """
                                for item in news_item
                                ])
        
        response = self.llm.invoke(promt_template.format(articles=articles_str))

        state['summary'] = response.content
        self.state['summary'] = state['summary']
        return self.state

    def save_result(self,state):
        frequency = self.state['frequency']
        summary = self.state['summary']
        filename = f"./AINews/{frequency}_summary.md"
        with open(filename, 'w') as f:
            f.write(f" # {frequency.capitalize()} AI News Summary")
            f.write(summary)
        self.state['filename'] =filename
        return self.state


