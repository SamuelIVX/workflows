# Inspect workflow jobs and composite steps without deserializing Ruby objects.
require 'yaml'

def pinned?(value)
  return false unless value.is_a?(String)

  (value.match?(%r{\A\./[\w./-]+\z}) && !value.split('/').include?('..')) ||
    value.match?(%r{\A[\w./-]+@[0-9a-f]{40}\z}) ||
    value.match?(%r{\Adocker://[\w./:-]+@sha256:[0-9a-f]{64}\z})
end

def valid?(document)
  return false unless document.is_a?(Hash)

  jobs = document.fetch('jobs', {}).values
  jobs << document['runs'] if document.key?('runs')
  jobs.all? do |job|
    [job, *job.fetch('steps', [])].all? do |item|
      !item.key?('uses') || pinned?(item['uses'])
    end
  end
end

if $PROGRAM_NAME == __FILE__
  files = Dir['.github/workflows/*.{yml,yaml}']
  abort 'No workflows found' if files.empty?
  files.concat(Dir.glob('**/action.{yml,yaml}', File::FNM_DOTMATCH))
  files.each do |file|
    abort "Unexpected link at #{file}" if File.symlink?(file)
    abort "Invalid or floating dependency in #{file}" unless valid?(YAML.safe_load(File.read(file), aliases: true))
  end
end
