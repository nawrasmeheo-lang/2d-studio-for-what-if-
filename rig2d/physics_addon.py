"""Trusted physics services for secondary character motion."""
from .secondary import Spring, spring_step, SecondaryChain, lock_foot, balance_offset

class PhysicsAddon:
    def start(self, context):
        publish = context.services["publish"]
        publish("physics.spring", spring_step)
        publish("physics.chain", SecondaryChain)
        publish("physics.foot_lock", lock_foot)
        publish("physics.balance", balance_offset)

    def stop(self):
        pass
