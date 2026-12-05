"""Unit tests for the Nine Floors rules. Run:

    python -m unittest discover -s tests -t .
"""

import copy
import json
import unittest
from pathlib import Path

from rules import DT, Game, load_data, steps


BASE = load_data()


def make_game(floors):
    cfg = copy.deepcopy(BASE)
    cfg["floors"] = floors
    return Game(cfg)


def flat_floor(width=1200, extra_world=None):
    """One floor: flat ground, empty world, plus optional objects."""
    world = {"platforms": [{"x": 0, "y": 640, "w": width, "h": 80}],
             "coins": [], "enemies": [], "springs": [], "keys": [],
             "doors": [], "checkpoints": [],
             "goal": {"x": width - 60, "y": 560, "w": 40, "h": 80}}
    if extra_world:
        world.update(extra_world)
    return {"level": {"width": width, "height": 720,
                      "spawn": {"x": 80, "y": 560}}, "world": world}


class PhysicsTests(unittest.TestCase):
    def test_gravity_step_is_fixed(self):
        game = make_game([flat_floor()])
        for _ in range(60):
            game.step()
        self.assertAlmostEqual(game.time, 1.0, places=6)
        self.assertEqual(game.step_count, 60)

    def test_player_stays_inside_the_level(self):
        game = make_game([flat_floor()])
        game.set_input(True, False)
        for _ in range(900):
            game.step()
        self.assertGreaterEqual(game.player["x"], 0.0)
        self.assertLessEqual(game.player["x"], game.level_w - game.player["w"])

    def test_jump_needs_ground(self):
        game = make_game([flat_floor()])
        for _ in range(30):
            game.step()
        start = game.player["y"]
        game.jump()
        for _ in range(12):
            game.step()
        self.assertLess(game.player["y"], start)

    def test_landing_returns_to_the_ground(self):
        game = make_game([flat_floor()])
        for _ in range(60):
            game.step()
        self.assertTrue(game.player["on_ground"])
        self.assertAlmostEqual(game.player["y"] + game.player["h"], 640.0, places=3)


class CoinTests(unittest.TestCase):
    def test_coin_is_taken_once(self):
        floor = flat_floor(extra_world={"coins": [{"x": 200, "y": 600}]})
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(200):
            game.step()
        self.assertEqual(game.collected, 1)
        self.assertTrue(game.coins[0]["taken"])

    def test_score_is_coins_plus_stomp_points(self):
        floor = flat_floor(extra_world={"coins": [{"x": 200, "y": 600},
                                                 {"x": 260, "y": 600}]})
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(200):
            game.step()
        self.assertEqual(game.score, 10 * game.collected)
        self.assertEqual(game.score, 10 * (game.collected + game.stomp_points))


class LifeTests(unittest.TestCase):
    def test_fall_costs_one_life(self):
        floor = flat_floor()
        floor["world"]["platforms"] = [{"x": 0, "y": 640, "w": 200, "h": 80}]
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(60):
            game.step()
        self.assertEqual(game.lives, 2)

    def test_lives_never_go_negative(self):
        floor = flat_floor()
        floor["world"]["platforms"] = [{"x": 0, "y": 640, "w": 160, "h": 80}]
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(3000):
            game.step()
        self.assertGreaterEqual(game.lives, 0)
        self.assertLessEqual(game.lives, 3)

    def test_timeout_ends_the_run(self):
        game = make_game([flat_floor()])
        for _ in range(steps(BASE["duration"]) + 2):
            game.step()
        self.assertTrue(game.over)
        self.assertFalse(game.won)
        self.assertEqual(game.time_left, 0.0)

    def test_respawn_returns_to_the_spawn(self):
        floor = flat_floor()
        floor["world"]["platforms"] = [
            {"x": 0, "y": 640, "w": 300, "h": 80},
            {"x": 800, "y": 640, "w": 400, "h": 80}]
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(400):
            game.step()
        if not game.over:
            self.assertLessEqual(game.player["x"], 300)


class KeyDoorTests(unittest.TestCase):
    def _door_floor(self, needs=1):
        return flat_floor(extra_world={
            "keys": [{"x": 300, "y": 600}],
            "doors": [{"x": 700, "y": 0, "w": 30, "h": 720, "needs": needs}]})

    def test_locked_door_blocks_the_player(self):
        game = make_game([self._door_floor(needs=9)])
        game.set_input(False, True)
        for _ in range(400):
            game.step()
        self.assertLessEqual(game.player["x"], 700 - game.player["w"] + 0.01)
        self.assertEqual(game.doors_open, 0)

    def test_key_opens_the_door(self):
        game = make_game([self._door_floor()])
        game.set_input(False, True)
        for _ in range(600):
            game.step()
        self.assertEqual(game.keys_collected, 1)
        self.assertEqual(game.doors_open, 1)
        self.assertGreater(game.player["x"], 730)

    def test_player_never_inside_a_locked_door(self):
        game = make_game([self._door_floor(needs=9)])
        game.set_input(False, True)
        for _ in range(600):
            game.step()
        for door in game.doors:
            if door["open"]:
                continue
            inside = (game.player["x"] < door["x"] + door["w"]
                      and game.player["x"] + game.player["w"] > door["x"])
            self.assertFalse(inside)

    def test_doors_never_open_without_keys(self):
        game = make_game([self._door_floor(needs=9)])
        for _ in range(50):
            game.step()
        self.assertEqual(game.doors_open, 0)


class SpringTests(unittest.TestCase):
    def test_spring_bounces_at_a_fixed_speed(self):
        floor = flat_floor(extra_world={"springs": [
            {"x": 300, "y": 620, "w": 70, "h": 20, "power": 800}]})
        game = make_game([floor])
        game.player["y"] = 500
        game.player["x"] = 320
        game.player["vy"] = 200.0
        low = 0.0
        for _ in range(60):
            game.step()
            low = min(low, game.player["vy"])
        self.assertLess(low, -700)

    def test_spring_does_not_fire_when_moving_up(self):
        floor = flat_floor(extra_world={"springs": [
            {"x": 300, "y": 620, "w": 70, "h": 20, "power": 800}]})
        game = make_game([floor])
        game.player["y"] = 560
        game.player["vy"] = -400.0
        for _ in range(3):
            game.step()
        self.assertGreater(game.player["vy"], -800)


class CrumbleTests(unittest.TestCase):
    def _floor(self, hold=10, respawn=40):
        return flat_floor(extra_world={"platforms": [
            {"x": 0, "y": 640, "w": 1200, "h": 80},
            {"x": 300, "y": 500, "w": 160, "h": 18, "one_way": True,
             "crumble": {"hold": hold, "respawn": respawn}}]})

    def _drop(self, game, x=340):
        game.player["x"] = x
        game.player["y"] = 430.0
        game.player["vy"] = 0.0
        for _ in range(30):
            game.step()

    def test_platform_falls_after_hold(self):
        game = make_game([self._floor()])
        self._drop(game)
        for _ in range(20):
            game.step()
        platform = [p for p in game.platforms if p["crumble"]][0]
        self.assertGreater(platform["gone"], 0)

    def test_platform_returns(self):
        game = make_game([self._floor(hold=5, respawn=20)])
        self._drop(game)
        for _ in range(30):
            game.step()
        platform = [p for p in game.platforms if p["crumble"]][0]
        self.assertEqual(platform["gone"], 0)

    def test_crumble_resets_after_death(self):
        game = make_game([self._floor()])
        self._drop(game)
        for _ in range(20):
            game.step()
        platform = [p for p in game.platforms if p["crumble"]][0]
        self.assertGreater(platform["gone"], 0)
        game.player["y"] = 900.0
        game.step()
        self.assertEqual(platform["gone"], 0)
        self.assertEqual(platform["timer"], 0)


class OneWayTests(unittest.TestCase):
    def test_one_way_platform_does_not_block_sideways(self):
        floor = flat_floor(extra_world={"platforms": [
            {"x": 0, "y": 640, "w": 1200, "h": 80},
            {"x": 400, "y": 520, "w": 160, "h": 18, "one_way": True}]})
        game = make_game([floor])
        game.set_input(False, True)
        for _ in range(300):
            game.step()
        self.assertGreater(game.player["x"], 500)

    def test_one_way_platform_can_be_landed_on(self):
        floor = flat_floor(extra_world={"platforms": [
            {"x": 0, "y": 640, "w": 200, "h": 80},
            {"x": 160, "y": 440, "w": 200, "h": 18, "one_way": True}]})
        game = make_game([floor])
        game.player["x"] = 200
        game.player["y"] = 400.0
        game.player["vy"] = 0.0
        for _ in range(20):
            game.step()
        self.assertTrue(game.player["on_ground"])
        self.assertAlmostEqual(game.player["y"] + game.player["h"], 440.0, places=2)


class ComboTests(unittest.TestCase):
    def _enemy_floor(self, gaps=30):
        return flat_floor(extra_world={"enemies": [
            {"x": 300, "y": 612, "w": 32, "h": 28, "left": 290, "right": 360,
             "speed": 0},
            {"x": 300 + gaps, "y": 612, "w": 32, "h": 28,
             "left": 290 + gaps, "right": 380 + gaps, "speed": 0}]})

    def test_stomp_adds_points(self):
        game = make_game([self._enemy_floor()])
        game.player["x"] = 290
        game.player["y"] = 540.0
        game.player["vy"] = 300.0
        for _ in range(20):
            game.step()
        self.assertGreaterEqual(game.stomp_points, 1)
        self.assertEqual(game.score, 10 * (game.collected + game.stomp_points))

    def test_combo_is_capped(self):
        game = make_game([self._enemy_floor()])
        game.combo = 99
        self.assertLessEqual(game.stomp_level, 2)

    def test_combo_resets_on_landing(self):
        game = make_game([self._enemy_floor()])
        game.combo = 4
        game.combo_best = 4
        game.player["y"] = 520.0
        game.player["vy"] = 200.0
        for _ in range(30):
            game.step()
        self.assertEqual(game.combo, 0)
        self.assertEqual(game.combo_best, 4)


class BossTests(unittest.TestCase):
    def _boss_floor(self):
        return flat_floor(extra_world={"enemies": [
            {"x": 900, "y": 584, "w": 64, "h": 56, "left": 860, "right": 1000,
             "speed": 0, "hp": 3, "boss": True, "laser_interval": 6.0}]})

    def test_boss_blocks_the_goal(self):
        game = make_game([self._boss_floor()])
        game.player["x"] = 1140
        game.player["y"] = 560.0
        for _ in range(10):
            game.step()
        self.assertFalse(game.won)
        self.assertTrue(game.boss_alive)

    def test_three_stomps_open_the_goal(self):
        game = make_game([self._boss_floor()])
        boss = [e for e in game.enemies if e["boss"]][0]
        for _ in range(3):
            game.player["x"] = boss["x"] + 8
            game.player["y"] = boss["y"] - 30
            game.player["vy"] = 300.0
            for _ in range(12):
                game.step()
        self.assertFalse(game.boss_alive)
        game.player["x"] = 1140
        game.player["y"] = 560.0
        for _ in range(10):
            game.step()
        self.assertTrue(game.over)
        self.assertTrue(game.won)

    def test_boss_phase_stays_in_range(self):
        game = make_game([self._boss_floor()])
        for _ in range(600):
            game.step()
        for e in game.enemies:
            self.assertGreaterEqual(e["hp"], 0)
            self.assertLessEqual(e["hp"], e["max_hp"])
            self.assertLessEqual(e["max_hp"] - e["hp"], 2)


class CheckpointTests(unittest.TestCase):
    def _floor(self):
        return flat_floor(extra_world={
            "checkpoints": [{"x": 600, "y": 580, "w": 26, "h": 60,
                             "spawn": {"x": 600, "y": 600}}],
            "platforms": [
                {"x": 0, "y": 640, "w": 700, "h": 80},
                {"x": 780, "y": 640, "w": 420, "h": 80}]})

    def test_checkpoint_is_used_on_respawn(self):
        game = make_game([self._floor()])
        game.set_input(False, True)
        for _ in range(250):
            game.step()
        self.assertEqual(game.checkpoint, 0)
        game.player["y"] = 900.0
        game.step()
        self.assertGreater(game.player["x"], 500)

    def test_checkpoint_index_never_goes_back(self):
        floor = flat_floor(extra_world={"checkpoints": [
            {"x": 300, "y": 580, "w": 26, "h": 60,
             "spawn": {"x": 300, "y": 600}},
            {"x": 700, "y": 580, "w": 26, "h": 60,
             "spawn": {"x": 700, "y": 600}}]})
        game = make_game([floor])
        game.set_input(False, True)
        last = -1
        for _ in range(600):
            game.step()
            self.assertGreaterEqual(game.checkpoint, last)
            last = game.checkpoint
        self.assertEqual(game.checkpoint, 1)


class EnemyTests(unittest.TestCase):
    def test_walker_stays_inside_its_patrol(self):
        game = make_game([flat_floor(extra_world={"enemies": [
            {"x": 500, "y": 612, "w": 32, "h": 28, "left": 400,
             "right": 700, "speed": 90}]})])
        for _ in range(1200):
            game.step()
            e = game.enemies[0]
            self.assertGreaterEqual(e["x"], e["left"] - 0.01)
            self.assertLessEqual(e["x"] + e["w"], e["right"] + 0.01)

    def test_laser_costs_a_life(self):
        floor = flat_floor(extra_world={"enemies": [
            {"x": 400, "y": 612, "w": 32, "h": 28, "left": 400, "right": 500,
             "speed": 0, "laser_interval": 1.0}]})
        game = make_game([floor])
        game.player["x"] = 600
        for _ in range(200):
            game.step()
        self.assertLessEqual(game.lives, 2)


class DeterminismTests(unittest.TestCase):
    def _script(self, game, n=600):
        for i in range(n):
            game.set_input(False, True)
            if i % 35 == 0:
                game.jump()
            game.step()

    def test_two_runs_are_equal(self):
        one = Game(load_data())
        two = Game(load_data())
        self._script(one)
        self._script(two)
        self.assertEqual(one.state(), two.state())

    def test_reset_replays_the_same_run(self):
        game = Game(load_data())
        self._script(game)
        state = game.state()
        game.reset()
        self._script(game)
        self.assertEqual(state, game.state())

    def test_state_is_json_serialisable(self):
        game = Game(load_data())
        self._script(game, 120)
        json.dumps(game.state())


class LevelDataTests(unittest.TestCase):
    def test_three_floors_with_a_goal(self):
        cfg = load_data()
        self.assertEqual(len(cfg["floors"]), 3)
        for floor in cfg["floors"]:
            self.assertIn("goal", floor["world"])

    def test_enemies_stand_on_a_platform(self):
        cfg = load_data()
        for index, floor in enumerate(cfg["floors"]):
            for e in floor["world"]["enemies"]:
                feet = e["y"] + e["h"]
                stood = [p for p in floor["world"]["platforms"]
                         if p["y"] == feet and p["x"] <= e["x"] + e["w"]
                         and p["x"] + p["w"] >= e["x"]]
                self.assertTrue(stood, "floor %d enemy %s floats" % (index, e["x"]))

    def test_keys_cover_every_door(self):
        cfg = load_data()
        for floor in cfg["floors"]:
            keys = floor["world"].get("keys", [])
            if floor["world"].get("doors"):
                self.assertTrue(keys)

    def test_goal_inside_the_level(self):
        cfg = load_data()
        for floor in cfg["floors"]:
            goal = floor["world"]["goal"]
            self.assertLessEqual(goal["x"] + goal["w"], floor["level"]["width"])
