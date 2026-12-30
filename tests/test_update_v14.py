from pathlib import Path
import pytest
from scripts.update_v14 import staged_update, snapshot

def test_staged_update_rollback_and_no_overwrite(tmp_path):
    before=snapshot()
    previous=tmp_path/'previous'
    previous.mkdir();(previous/'approved.json').write_text('previous model')
    dest=tmp_path/'new-candidate'
    def bad(stage):
        (stage/'partial.json').write_text('incomplete')
        raise RuntimeError('simulated training failure')
    with pytest.raises(RuntimeError):staged_update(dest,bad)
    assert not dest.exists()
    assert list(tmp_path.glob('.staging-*'))==[]
    assert (previous/'approved.json').read_text()=='previous model'
    def good(stage):(stage/'candidate.json').write_text('review only')
    assert staged_update(dest,good)==dest
    assert (dest/'candidate.json').read_text()=='review only'
    with pytest.raises(FileExistsError):staged_update(dest,bad)
    assert snapshot()==before
