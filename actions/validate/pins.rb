# Verify action references in workflow and composite YAML without loading objects.
require 'yaml'

def valid?(node)
  case node
  when Hash
    node.all? do |key, value|
      if key == 'uses'
        value.is_a?(String) && (value.match?(%r{\A\./[\w./-]+\z}) && !value.split('/').include?('..') ||
          value.match?(%r{\A[\w./-]+@[0-9a-f]{40}\z}))
      else
        valid?(value)
      end
    end
  when Array then node.all? { |item| valid?(item) }
  else true
  end
end

if $PROGRAM_NAME == __FILE__
  files = Dir['.github/workflows/*.{yml,yaml}', '**/action.{yml,yaml}', '.github/actions/**/action.{yml,yaml}']
  abort 'No workflows found' if files.empty?
  files.each do |file|
    abort "Invalid or floating dependency in #{file}" unless valid?(YAML.safe_load(File.read(file)))
  end
end
