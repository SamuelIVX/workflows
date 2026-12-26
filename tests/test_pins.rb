# Exercise YAML pin checks including mappings and composite steps.
require 'minitest/autorun'
require_relative '../actions/validate/pins'
class PinTest < Minitest::Test
  def test_refs
    assert pinned?("owner/action@#{'b'*40}")
    assert pinned?('./actions/local')
    refute valid?({'jobs'=>{'a'=>{'uses'=>'org/repo/.github/workflows/a.yml@main'}}})
    refute valid?({'runs'=>{'steps'=>[{'uses'=>'owner/action@v1'}]}})
    refute pinned?('./../outside')
  end
end

class WorkflowTest < Minitest::Test
  def test_yaml
    workflow = YAML.safe_load("env: &e {uses: npm}\njobs: {test: {env: *e}}", aliases: true)
    assert valid?(workflow)
    assert pinned?("docker://alpine@sha256:#{'a'*64}")
    refute pinned?("docker://alpine:latest")
    refute valid?({'jobs'=>{'a'=>{'steps'=>[{'uses'=>'floating/action@main'}]}}})
  end
end
