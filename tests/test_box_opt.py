import os
import shlex
import shutil
from fractions import Fraction as F
from pathlib import Path

import pandas as pd
import pytest

from gral.box_opt import main, box_opt
from gral.utils import read_scl_file_as_ratios

TEST_DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize(
    "scl_file, arg_str, expected_output",
    [
        (
            "baglama.scl",
            "",
            """
*        *        1024/729 128/81   16/9     2/1     

256/243  32/27    4/3      3/2      27/16    243/128 

1/1      9/8      81/64    16/11    5/3      15/8    

*        12/11    5/4      *        *        *       




*        *        11/8     *        *        2/1     

*        *        *        3/2      *        *       

1/1      *        *        *        *        *       

*        *        5/4      *        *        *       



Wrote baglama-template.csv

""",
        ),
        (
            "baglama.scl",
            "-f",
            """
*        15/8     243/128  2/1     

*        5/3      27/16    16/9    

*        16/11    3/2      128/81  

5/4      81/64    4/3      1024/729

12/11    9/8      32/27    *       

*        1/1      256/243  *       




*        *        *        2/1     

*        *        *        *       

*        *        3/2      *       

5/4      *        *        11/8    

*        *        *        *       

*        1/1      *        *       



Wrote baglama-template.csv

""",
        ),
        (
            "baglama.scl",
            "-b 5/4 2/1",
            """
*        1024/729 128/81   16/9     2/1      *       

*        *        16/11    5/3      15/8     *       

256/243  32/27    4/3      3/2      27/16    243/128 

*        12/11    5/4      *        *        *       

*        1/1      9/8      81/64    *        *       




*        *        *        2/1     

*        *        *        *       

*        *        3/2      *       

*        5/4      11/8     *       

1/1      *        *        *       



Wrote baglama-template.csv

""",
        ),
        (
            "baglama.scl",
            "-w 0 1",
            """
*        5/3      15/8     *        *        *       

5/4      1024/729 128/81   16/9     2/1      *       

256/243  32/27    4/3      3/2      27/16    243/128 

*        1/1      9/8      81/64    16/11    *       

*        *        *        12/11    *        *       




5/4      11/8     *        *        2/1     

*        *        *        3/2      *       

*        1/1      *        *        *       



Wrote baglama-template.csv

""",
        ),
        (
            "baglama.scl",
            "-p 20",
            """
*        *        16/11    5/3      15/8     *       

12/11    5/4      1024/729 128/81   16/9     2/1     

256/243  32/27    4/3      3/2      27/16    243/128 

1/1      9/8      81/64    *        *        *       




*        5/4      *        *        *        2/1     

*        *        *        3/2      *        *       

1/1      *        *        *        *        *       

*        *        *        11/8     *        *       



Wrote baglama-template.csv

""",
        ),
        # Finds Wilson's template for Fig 24 D'alessandro (all 38 notes)
        (
            "xen12-wilson-24-dalessandro.scl",
            "-w 0 1",
            """
*          121/64     *          *          *          *          *          *         

*          3465/2048  231/128    495/256    *          *          *          *         

*          385/256    77/48      55/32      945/512    63/32      *          *         

10395/8192 693/512    1485/1024  99/64      105/64     7/4        15/8       2/1       

1155/1024  77/64      165/128    11/8       189/128    405/256    27/16      *         

2079/2048  4455/4096  297/256    315/256    21/16      45/32      3/2        *         

*          *          33/32      35/32      7/6        5/4        945/704    *         

*          *          *          *          135/128    9/8        *          *         

*          *          *          *          *          1/1        *          *         




*          *          7/4        *          2/1       

11/8       *          *          *          *         

*          *          *          3/2        *         

*          *          5/4        *          *         

*          *          *          *          *         

*          *          1/1        *          *         



Wrote xen12-wilson-24-dalessandro-template.csv

"""
        ),
        # Finds a different template for genus 1*3*5*7*9*11 (32 note subset of D'alessandro)
        #
        # Without specifying a basis, there are multiple optimal solutions
        # (specifying a basis avoids a flaky test).
        (
            "xen12-wilson-20b-genus.scl",
            "-w 0 1 -b 3/2 2/1",
            """
*          *          *          *          231/128    *          *          *          *         

*          77/64      693/512    385/256    3465/2048  7/4        63/32      *          *         

2079/2048  1155/1024  10395/8192 21/16      189/128    105/64     945/512    *          *         

*          *          35/32      315/256    11/8       99/64      55/32      495/256    2/1       

*          *          33/32      297/256    165/128    1485/1024  3/2        27/16      15/8      

*          *          *          1/1        9/8        5/4        45/32      *          *         

*          *          *          *          135/128    *          *          *          *         




*          *          7/4        *          *          *         

*          *          *          *          *          *         

*          11/8       *          *          *          2/1       

*          *          *          3/2        *          *         

1/1        *          5/4        *          *          *         



Wrote xen12-wilson-20b-genus-template.csv

"""
        ),
        # Finds the D'alessandro template for genus 1*3*5*7*9*11 with a loose pitch grid
        # constraint (50 cents) and imposing that 3/2 and 2/1 form a basis.
        #
        # Musically these constraints are quite natural; the pitch grid makes the
        # keyboard roughly isomorphic, and the 3/2, 2/1 basis means all keys can be
        # reached moving by fifths and octaves (one interpretation of Bosanquet).
        (
            "xen12-wilson-20b-genus.scl",
            "-w 0 1 -p 50 -b 3/2 2/1",
            """
*          3465/2048  231/128    495/256    *          *          *          *         

*          385/256    *          55/32      945/512    63/32      *          *         

10395/8192 693/512    1485/1024  99/64      105/64     7/4        15/8       2/1       

1155/1024  77/64      165/128    11/8       189/128    *          27/16      *         

2079/2048  *          297/256    315/256    21/16      45/32      3/2        *         

*          *          33/32      35/32      *          5/4        *          *         

*          *          *          *          135/128    9/8        *          *         

*          *          *          *          *          1/1        *          *         




*          *          7/4        *          2/1       

11/8       *          *          *          *         

*          *          *          3/2        *         

*          *          5/4        *          *         

*          *          *          *          *         

*          *          1/1        *          *         



Wrote xen12-wilson-20b-genus-template.csv

"""
        ),
        # Finds Wilson's Partch mapping for Partch's scale minus 10/9 and 20/11 (41 tones)
        (
            "xen03-wilson-partch.scl",
            "-w 0 1",
            """
*      *      64/33  *      *      *      *      *      *     

*      18/11  12/7   9/5    40/21  2/1    *      *      *     

*      16/11  32/21  8/5    27/16  16/9   15/8   160/81 *     

*      9/7    27/20  10/7   3/2    11/7   5/3    7/4    11/6  

12/11  8/7    6/5    14/11  4/3    7/5    40/27  14/9   *     

*      81/80  16/15  9/8    32/27  5/4    21/16  11/8   *     

*      *      *      1/1    21/20  11/10  7/6    11/9   *     

*      *      *      *      *      *      33/32  *      *     




*      *      2/1    *      *     

*      *      *      *      *     

*      3/2    *      *      7/4   

*      *      *      *      *     

*      *      5/4    *      11/8  

1/1    *      *      *      *     



Wrote xen03-wilson-partch-template.csv

""",
        ),
        # Mapping for Partch's full scale (43 tones)
        (
            "xen03-secor-partch.scl",
            "",
            """
*      *      20/11  *      15/8   40/21  64/33  160/81 2/1    *      *     

*      *      *      18/11  5/3    27/16  12/7   7/4    16/9   9/5    11/6  

*      *      10/7   16/11  40/27  3/2    32/21  14/9   11/7   8/5    *     

*      5/4    14/11  9/7    21/16  4/3    27/20  11/8   7/5    *      *     

12/11  10/9   9/8    8/7    7/6    32/27  6/5    11/9   *      *      *     

*      *      1/1    81/80  33/32  21/20  16/15  *      11/10  *      *     




*      *      *      *      *      *      *      2/1   

*      *      *      *      *      *      7/4    *     

*      *      *      *      3/2    *      *      *     

5/4    *      *      *      *      *      11/8   *     

*      *      *      *      *      *      *      *     

*      1/1    *      *      *      *      *      *     



Wrote xen03-secor-partch-template.csv

""",
        ),
    ],
    ids=lambda x: x if len(x) < 100 else "",
)
def test_box_opt(scl_file, arg_str, expected_output, capsys, tmp_path):
    orig_dir = Path.cwd()
    try:
        os.chdir(tmp_path)
        shutil.copy2(TEST_DATA / scl_file, tmp_path)
        arg_list = shlex.split(f"{scl_file} {arg_str}")
        main(arg_list)
        output = capsys.readouterr().out
        # Output has solver logs at the beginning
        output_tail = "\n".join(
            output.split("\n")[-(expected_output.count("\n") + 1) :]
        )
        assert output_tail == expected_output
    finally:
        os.chdir(orig_dir)


def test_template_csv(tmp_path):
    scl_file = "baglama.scl"
    orig_dir = Path.cwd()
    expected_template_df = pd.DataFrame(
        {
            "ratio": ["5/4", "11/8", "3/2", "2"],
            "x": [2, 2, 3, 5],
            "y": [-1, 2, 1, 2],
        }
    )
    try:
        os.chdir(tmp_path)
        shutil.copy2(TEST_DATA / scl_file, tmp_path)
        main([scl_file])
        template_path = f"{Path(scl_file).stem}-template.csv"
        template_df = pd.read_csv(template_path)
        assert template_df.equals(expected_template_df)
    finally:
        os.chdir(orig_dir)


def test_box_opt_cents():
    scl_file = "ratios-and-cents.scl"
    scl_path = TEST_DATA / scl_file

    with pytest.raises(ValueError) as e:
        main([str(scl_path)])
    assert str(e.value) == "Scale contains tones specified in cents: 700.0"


def test_model(tmp_path):
    ratios = read_scl_file_as_ratios(TEST_DATA / "baglama.scl")
    A_df, model = box_opt(
        ratios,
        basis=[F(5, 4), F(3, 2)],
        pitch_grid_tol=50,
        objective_weights={"box": 1.0, "X_diff": 1e-4},
    )
    output_path = tmp_path / "model.pb.txt"
    print(output_path)
    model.export_to_file(str(output_path))
    output_model_str = output_path.read_text()
    ref_model_str = (TEST_DATA / "ref-model.pb.txt").read_text()
    assert output_model_str == ref_model_str
