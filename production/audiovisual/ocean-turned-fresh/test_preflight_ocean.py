from preflight_ocean import design_findings,minimum_frames
import pytest
def run(**kw):
    label=dict(cap_px=40,text='Relative to the hull',consecutive_full_frames=56,box_complete=True,watermark_clear=True,keyed_at_entry=True)
    label.update(kw)
    return design_findings([label],[144,56],200,70,-15,-1)
def test_boundary():
    assert not run() and minimum_frames(1)==48 and minimum_frames(8)==88
    assert run(consecutive_full_frames=55) and run(cap_px=29) and run(cap_px=39,space_for_40=True)
    assert not run(cap_px=30,space_for_40=False)
@pytest.mark.parametrize('k',['box_complete','keyed_at_entry','watermark_clear'])
def test_integrity(k):
    assert run(**{k:None})
def test_empty():
    with pytest.raises(ValueError):run(text='')
    with pytest.raises(ValueError):design_findings([],[],0,0,-14,0)
def test_defects():
    label=dict(cap_px=40,text='One',consecutive_full_frames=48,box_complete=True,watermark_clear=True,keyed_at_entry=True)
    assert design_findings([label],[145,55],200,69,-16.85,-0.5)==['static','water-share','loudness','peak']
