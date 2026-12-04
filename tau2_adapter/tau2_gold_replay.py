"""Replay tau2 gold actions with a scripted agent/user (no LLM) and print rewards. Used by validate_checks.
Prints: TASK <id> <gold_reward> <do_nothing_reward>"""
import sys

from pydantic import BaseModel
from tau2.agent.base_agent import HalfDuplexAgent
from tau2.data_model.message import AssistantMessage, ToolCall, UserMessage
from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
from tau2.domains.airline.environment import get_environment, get_tasks
from tau2.evaluator.evaluator import EvaluationType
from tau2.orchestrator.orchestrator import Orchestrator
from tau2.runner.simulation import run_simulation
from tau2.user.user_simulator import UserSimulator


class S(BaseModel):
    i: int = 0


class ScriptAgent(HalfDuplexAgent):
    def __init__(self, tools, domain_policy, actions, say):
        super().__init__(tools=tools, domain_policy=domain_policy)
        self.actions, self.say = actions, say

    def get_init_state(self, message_history=None):
        return S()

    def set_seed(self, seed):
        pass

    def generate_next_message(self, message, state):
        if state.i < len(self.actions):
            a = self.actions[state.i]
            state.i += 1
            return AssistantMessage(role="assistant", tool_calls=[ToolCall(id=f"c{state.i}", name=a.name,
                                                                         arguments=a.arguments, requestor="assistant")]), state
        return AssistantMessage(role="assistant", content=self.say), state


class ScriptUser(UserSimulator):
    def _generate_next_message(self, message, state):
        n = len([m for m in state.messages if isinstance(m, UserMessage)])
        state.messages.append(message)
        return UserMessage(role="user", content="I need help with my reservation." if n == 0 else "Thanks ###STOP###")


def reward(task, actions, say):
    env = get_environment()
    agent = ScriptAgent(env.get_tools(), env.get_policy(), actions, say)
    user = ScriptUser(llm="none", instructions=task.user_scenario, tools=None)
    orch = Orchestrator(domain="airline", agent=agent, user=user, environment=env, task=task, max_steps=200, max_errors=10)
    sim = run_simulation(orch, evaluation_type=EvaluationType.ALL,
                         communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING))
    return sim.reward_info.reward


tasks = {t.id: t for t in get_tasks("base")}
for tid in sys.argv[1:]:
    t = tasks[tid]
    info = " ".join(t.evaluation_criteria.communicate_info or [])
    g = reward(t, t.evaluation_criteria.actions or [], ("Done. " + info).strip())
    # do-nothing agent: no actions and no required information communicated
    n = reward(t, [], "Sorry, I cannot help with that.")
    print(f"TASK {tid} {g} {n}", flush=True)
