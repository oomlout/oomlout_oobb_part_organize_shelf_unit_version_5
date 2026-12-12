"""Shared project CAD contract tests; no CAD process is started."""
import copy
from contextlib import chdir
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
import working_cad


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CadContractTests(unittest.TestCase):
    def test_populate_declares_type_and_output_flags(self):
        writer=Mock()
        helpers=SimpleNamespace(build_oomp_id=lambda item:'sample',write_extras=writer)
        with patch.dict(sys.modules,{'oomp_populate_helper':helpers,'working_oomp_populate_extra_detail':SimpleNamespace(main=lambda **kwargs:None)}):
            populate=load('population_contract',PROJECT/'working_oomp_populate.py')
            with TemporaryDirectory() as project, chdir(project):
                populate.main()
        options=writer.call_args.args[0]
        self.assertTrue(options)
        for option in options:
            self.assertEqual(option['oobb_details']['oobb_type'],option['oobb_type'])
            self.assertTrue(option['oobb_type'])
            for flag in ('run_scad','run_solidcraft'):
                if flag == 'run_solidcraft':
                    working_cad.solidcraft_mode(option['oobb_details'][flag])
                else:
                    self.assertIs(type(option['oobb_details'][flag]),bool)
                if flag in option:
                    self.assertEqual(option['oobb_details'][flag],option[flag])

    def test_populate_rereads_manual_parts_and_keeps_dimension_variants(self):
        writer = Mock()
        modules = {
            "oomp_populate_helper": SimpleNamespace(build_oomp_id=Mock(), write_extras=writer),
            "working_oomp_populate_extra_detail": SimpleNamespace(main=Mock()),
        }
        with TemporaryDirectory() as project, chdir(project), patch.dict(sys.modules, modules):
            populate = load("manual_population", PROJECT / "working_oomp_populate.py")
            source = Path("working_manual.yaml")
            source.write_text("options:\n- {type_name: hole_cover, diameter: 40, depth: 15, hole_top_diameter: 30}\n")
            populate.main()
            first = writer.call_args.args[0][1]
            self.assertEqual(first["oobb_details"]["oobb_type"], "hole_cover")
            with source.open("a") as handle:
                handle.write("- {type_name: hole_cover, diameter: 45, depth: 15, hole_top_diameter: 30}\n")
                handle.write("- {taxonomy_1: hardware, taxonomy_2: bearing}\n")
            saved = source.read_bytes()
            populate.main()
            _, original, variant, bearing = writer.call_args.args[0]
            self.assertEqual(original, first)
            self.assertNotEqual(original["taxonomy_4"], variant["taxonomy_4"])
            self.assertEqual(bearing["taxonomy_2"], "bearing")
            self.assertEqual(source.read_bytes(), saved)

    def test_scad_dispatches_type_instead_of_variant_and_skips_disabled(self):
        selected=Mock(side_effect=RuntimeError('selected type'))
        recipes=SimpleNamespace(get_plate=selected,get_base=Mock(),get_basic=Mock())
        oobb=SimpleNamespace(get_default_thing=lambda **kwargs:{})
        with patch.dict(sys.modules,{'oobb':oobb,'working_scad':recipes}):
            scad=load('scad_contract',PROJECT/'scad_help.py')
        part={'oobb_name':'basic','oobb_details':{'oobb_type':'plate'},'kwargs':{'oobb_type':'plate','run_scad':True,'run_solidcraft':True,'depth':3}}
        with self.assertRaisesRegex(RuntimeError,'selected type'):
            scad.make_scad_generic(part)
        self.assertEqual(selected.call_count,1)
        self.assertNotIn('oobb_type',selected.call_args.kwargs)
        self.assertNotIn('run_scad',selected.call_args.kwargs)
        recipes.get_basic.assert_not_called()
        recipes.get_base.assert_not_called()
        part['oobb_details']['run_scad']=False
        scad.make_scad_generic(part)
        self.assertEqual(selected.call_count,1)

    def test_new_type_needs_only_matching_backend_function(self):
        part={'oobb_name':'basic','oobb_details':{'oobb_type':'bracket'}}
        native=SimpleNamespace(get_bracket=lambda:'native bracket')
        scad=SimpleNamespace(get_bracket=lambda:'scad bracket')
        self.assertEqual(working_cad.resolve_builder(native,part)(),'native bracket')
        self.assertEqual(working_cad.resolve_builder(scad,part)(),'scad bracket')
        with self.assertRaisesRegex(ValueError,'get_bracket'):
            working_cad.resolve_builder(SimpleNamespace(get_base=lambda:None),part,legacy_fallback=True)

    def test_initial_recipes_match_but_are_independently_editable(self):
        def append(thing,**kwargs):
            thing['requests'].append(copy.deepcopy(kwargs))
        with patch.dict(sys.modules,{'oobb':SimpleNamespace(append_full=append), 'oobb_solidcraft':SimpleNamespace(api=SimpleNamespace(append_full=append)), 'scad_help':SimpleNamespace()}):
            scad=load('scad_recipe_contract',PROJECT/'working_scad.py')
            native=load('native_recipe_contract',PROJECT/'working_solidcraft.py')
            for width,height,depth in ((1,1,3),(3,3,3),(3,3,6)):
                a,b={'requests':[]},{'requests':[]}
                scad.get_plate(a,width=width,height=height,depth=depth)
                native.get_plate(b,width=width,height=height,depth=depth)
                self.assertEqual(a,b)
            with patch.object(native,'get_plate',return_value='edited'):
                self.assertEqual(working_cad.resolve_builder(native,{'oobb_details':{'oobb_type':'plate'}})({}),'edited')
                self.assertIsNot(working_cad.resolve_builder(scad,{'oobb_details':{'oobb_type':'plate'}}),native.get_plate)
