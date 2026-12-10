import tempfile, unittest
from pathlib import Path
from luma.game import (Animation, Body, GameRuntime, MockBackend, Scene, Sprite,
                       circle_intersects, intersects, rect_intersects, init_project, build_project)
from luma.cli import compile_source
from luma.interpreter import Interpreter

class EngineTests(unittest.TestCase):
    def runtime(self, source=""):
        root=Path(tempfile.mkdtemp())
        interp=Interpreter(source=source,filename=str(root/"src/main.luma"))
        backend=MockBackend()
        return GameRuntime(interp,root,backend),backend,interp
    def test_rectangle_and_circle_collision(self):
        a=Sprite(x=0,y=0,width=20,height=20);b=Sprite(x=15,y=0,width=20,height=20)
        self.assertTrue(rect_intersects(a,b));self.assertTrue(intersects(a,b))
        b.x=40;self.assertFalse(rect_intersects(a,b))
        a.radius=10;b.radius=10;b.x=19
        self.assertTrue(circle_intersects(a,b))
        b.x=21;self.assertFalse(circle_intersects(a,b))
    def test_body_delta_time_and_static(self):
        body=Body(gravity=__import__("luma.game",fromlist=["Vec2"]).Vec2(0,10))
        body.step(.5);self.assertAlmostEqual(body.velocity.y,5)
        body.static=True;body.step(1);self.assertAlmostEqual(body.velocity.y,5)
    def test_scene_lifecycle_and_switch(self):
        rt,_,_=self.runtime();a=rt.create_scene("A");b=rt.create_scene("B")
        obj=Sprite();rt.add_to_scene(obj,a);self.assertIn(obj,a.objects)
        rt.remove(obj);self.assertNotIn(obj,a.objects)
        rt.switch_scene("B");self.assertIs(rt.scene,b)
        with self.assertRaises(Exception):rt.switch_scene("missing")
    def test_tick_updates_physics_and_clamps_delta(self):
        rt,backend,_=self.runtime();rt.create_scene("Main")
        obj=Sprite();rt.scene.add(obj);rt.add_body(obj,{"velocity":[10,0]})
        rt.tick(1.0);self.assertAlmostEqual(obj.x,1.0);self.assertAlmostEqual(rt.last_dt,.1)
        rt.step(.016);self.assertEqual(len(backend.frames),1)
    def test_luma_callbacks_and_input(self):
        source='''let player = sprite(nil, {x: 10, y: 20})
function update(delta)
    player.move(100 * delta, 0)
end
'''
        rt,_,interp=self.runtime(source);rt.create_scene("Main")
        interp.run(compile_source(source,"game.luma"))
        update=interp.globals.get("update");player=interp.globals.get("player")
        rt.tick(.5,update);self.assertAlmostEqual(player.x,20)
        rt.keys={"space"};self.assertIn("space",rt.keys)
    def test_animation_timing(self):
        anim=Animation([0,1,2],fps=2,loop=False);anim.update(.5);self.assertEqual(anim.index,1)
        anim.update(1);self.assertTrue(anim.finished);self.assertEqual(anim.index,2)
    def test_game_project_init_and_build(self):
        root=Path(tempfile.mkdtemp())/"demo";init_project(root,"demo")
        self.assertTrue((root/"src/main.luma").is_file())
        built=build_project(root);self.assertTrue((built/"src/main.luma").is_file())
        self.assertTrue((built/"BUILD-INFO.txt").is_file())
    def test_sprite_asset_path_and_missing_asset(self):
        rt,_,_=self.runtime();rt.create_scene("main")
        with self.assertRaises(Exception):rt.create_sprite("../secret.png")
        with self.assertRaises(Exception):rt.create_sprite("missing.png")
    def test_sprite_properties_are_writable_from_luma(self):
        source='''let player = sprite(nil, {x: 10, y: 20})
set player.x = 55
set player.visible = false
'''
        rt,_,interp=self.runtime(source);rt.create_scene("Main")
        interp.run(compile_source(source,"properties.luma"))
        player=interp.globals.get("player")
        self.assertEqual(player.x,55)
        self.assertFalse(player.visible)
    def test_cli_game_commands(self):
        from luma.game import main
        root=Path(tempfile.mkdtemp())/"cli-game"
        self.assertEqual(main(["init",str(root)]),0)
        self.assertEqual(main(["build",str(root)]),0)

if __name__=="__main__":unittest.main()
