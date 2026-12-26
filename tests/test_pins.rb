# Exercise YAML pin checks including mappings and composite steps.
require 'minitest/autorun'
require_relative '../actions/validate/pins'
class PinTest < Minitest::Test
  def test_refs
    assert valid?({'uses'=>"owner/action@#{'b'*40}"})
    assert valid?({'uses'=>'./actions/local'})
    refute valid?({'jobs'=>{'a'=>{'uses'=>'org/repo/.github/workflows/a.yml@main'}}})
    refute valid?({'runs'=>{'steps'=>[{'uses'=>'owner/action@v1'}]}})
    refute valid?({'uses'=>'./../outside'})
  end
end
