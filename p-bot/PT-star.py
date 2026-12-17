import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ares-sc2" / "src"))
sys.path.insert(0, str(ROOT / "ares-sc2"))

from ares import AresBot  # pyright: ignore[reportMissingImports]
from ares.behaviors.macro import (  # pyright: ignore[reportMissingImports]
    AutoSupply,
    BuildWorkers,
    ExpansionController,
    GasBuildingController,
    MacroPlan,
    Mining,
    ProductionController,
    SpawnController,
    UpgradeController,
)
from sc2 import maps
from sc2.data import Difficulty, Race
from sc2.ids.unit_typeid import UnitTypeId
from sc2.ids.upgrade_id import UpgradeId
from sc2.main import run_game
from sc2.player import Bot, Computer


class PTstar(AresBot):
    # PT* is the Protoss agent of T*.
    # The agent works in two main way.
    # 
    # A macro network:
    #   - idea  : The idea is that training a network to micro manage
    #             probes, units, building placement, etc... is unefficient,
    #             most of those are mostly irrelevant, what makes a good player/ai
    #             is mostly good game reading/comprhension and good micro management
    #             of units.
    #   - inputs: ...
    #   - output: ...
    #
    # A squad network:
    #   - idea  : The idea is that the squad network contol n agents
    #             where the agents are units the idea is that classic
    #             unit ai is limited by defined behaviors where in that case
    #             we can hope it adapt to most situation.
    #   - inputs: ...
    #   - output: ...
    #
    # Some useful precisions:
    #   - as of now, only the opening and a default macro plan is implemented.
    #   - The opening is light, see in opening.yaml.

    def __init__(self, game_step_override: int | None = None):
        super().__init__(game_step_override)

    async def on_start(self):
        await super().on_start()

    async def on_step(self, iteration: int):

        if iteration == 0:
            await self.chat_send("(glhf)")

        # Aresbot on_step
        await super().on_step(iteration)

        # Handle probes behavior (flee, speed mining, etc...) in one line, what a great thing.
        self.register_behavior(Mining())

        # Macro only starts once the opening is done
        if self.build_order_runner.build_completed:
            self.register_behavior(self.macro_plan())

    def macro_plan(self) -> MacroPlan:
        # Return a plan for the macro play,
        # For now it is a predetermined plan.

        # The army composition
        composition = {UnitTypeId.STALKER: {"proportion": 1.0, "priority": 0}}

        # Number of current bases and target bases
        bases = len(self.townhalls)
        target_bases = 3

        plan = MacroPlan()
        
        # Make supply, always at first nexus
        plan.add(AutoSupply(base_location=self.start_location))
        
        # Target 22 probes per nexus, maximum 55
        plan.add(BuildWorkers(to_count=min(22 * bases, 55)))

        # Target n bases
        plan.add(ExpansionController(target_bases))
        
        # Target 2 assimilator per nexus
        plan.add(GasBuildingController(to_count=2 * len(self.townhalls.ready)))
        
        # Make the structures needed for our composition
        plan.add(ProductionController(composition, base_location=self.start_location))
        
        # Spawn the units
        plan.add(SpawnController(composition))

        plan.add(UpgradeController([UpgradeId.PROTOSSGROUNDWEAPONSLEVEL1, 
                                    UpgradeId.BLINKTECH,
                                    UpgradeId.PROTOSSGROUNDARMORSLEVEL1], base_location=self.start_location))
        
        return plan


if __name__ == "__main__":
    run_game(
        maps.get("PylonAIE_v4"),
        [Bot(Race.Protoss, PTstar()), Computer(Race.Random, Difficulty.VeryEasy)],
        realtime=True
    )