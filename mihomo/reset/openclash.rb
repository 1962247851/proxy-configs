# frozen_string_literal: true
require 'yaml'
File.umask(0o077)
ROOT = File.expand_path('..', __dir__)
URL = 'https://raw.githubusercontent.com/1962247851/proxy-configs/main/mihomo/defaults.yaml'

def option(flag, fallback)
  i = ARGV.index(flag)
  return fallback unless i
  ARGV.delete_at(i)
  ARGV.delete_at(i) or abort("缺少 #{flag} 参数")
end

def curl(*args, input: '')
  result = IO.popen(['curl', '-q', '-fsS', '--noproxy', '*', '--max-time', '15', *args], 'r+') do |io|
    io.write(input)
    io.close_write
    io.read
  end
  raise 'curl' unless $?.success?
  result
end

def api(path = '', *args)
  curl('-K', '-', *args, "http://127.0.0.1:#{PORT}/proxies#{path}", input: HEADER)
end

def snapshot(target)
  groups = YAML.safe_load(api).fetch('proxies')
  out = {}
  target.each do |k, v|
    g = groups.fetch(k)
    raise 'invalid' unless g['type'] == 'Selector' && g.fetch('all').include?(v) && g['now'].is_a?(String)
    out[k] = g['now']
  end
  out
end

def select_group(k, v)
  id = k.bytes.map { |b| '%%%02X' % b }.join
  raise 'invalid name' if v.match?(/[[:cntrl:]]/)
  escaped = v.gsub(/["\\]/) { |ch| "\\#{ch}" }
  api("/#{id}", '-X', 'PUT', '-H', 'Content-Type: application/json', '--data', %({"name":"#{escaped}"}))
end

def apply(changes, before)
  raise 'concurrent update' unless snapshot(changes) == before
  sent = []
  begin
    changes.each do |k, v|
      sent << k
      select_group(k, v)
    end
    raise 'verify' unless snapshot(changes) == changes
  rescue StandardError, Interrupt
    sent.reverse_each do |k|
      begin
        select_group(k, before[k])
      rescue StandardError
        warn "回退请求失败 #{k}"
      end
    end
    abort(snapshot(before) == before ? '切换失败，已回退' : '回退不完整，请用备份恢复')
  end
end

begin
  write = ARGV.delete('--apply')
  local = ARGV.delete('--local')
  scope = option('--scope', 'all')
  restore = option('--restore', nil)
  config = option('--config', '/etc/openclash/OR-SUB.yaml')
  abort '参数错误' unless ARGV.empty? && %w[all relay apps].include?(scope) && (!restore || scope == 'all')
  conf = YAML.load_file(config, aliases: true)
  PORT = Integer(conf.fetch('external-controller').split(':').last)
  secret = conf['secret'].to_s
  abort '控制器口令格式不支持' if secret.match?(/["\\[:cntrl:]]/)
  HEADER = secret.empty? ? '' : "header = \"Authorization: Bearer #{secret}\"\n"
  ref = YAML.load_file("#{ROOT}/defaults.yaml").fetch('defaults')
  if restore
    backup = YAML.safe_load(File.read(restore))
    abort '备份对应其他配置' unless backup['config'] == File.expand_path(config) && backup['port'] == PORT
    target = backup.fetch('before')
    abort '无效备份' unless (target.keys - ref.keys).empty?
  else
    doc = local ? nil : YAML.safe_load(curl('--max-filesize', '65536', URL))
    abort '策略结构变化，请更新工具' if doc && (doc['version'] != 1 || doc.fetch('defaults').keys.sort != ref.keys.sort)
    target = (doc ? doc['defaults'] : ref).select do |k, _|
      case scope
      when 'relay' then k.start_with?('🔗 住宅中转专用')
      when 'apps' then !k.start_with?('🔗 住宅中转专用', '🚀 ', '📦 下载出口', '🛡️ ')
      else true
      end
    end
  end
  abort '目标为空' if target.empty?
  now = snapshot(target)
  changes = target.reject { |k, v| now[k] == v }
  puts "检查 #{target.size} 组，差异 #{changes.size} 组"
  changes.each { |k, v| puts "#{k} #{now[k]} → #{v}" }
  exit unless write && !changes.empty?
  before = now.select { |k, _| changes.key?(k) }
  folder = File.join(ENV.fetch('HOME'), 'or-reset-backups')
  Dir.mkdir(folder, 0o700) unless Dir.exist?(folder)
  path = "#{folder}/choices-#{Time.now.to_i}-#{Process.pid}.yaml"
  File.open(path, 'wx', 0o600) do |f|
    f.write(YAML.dump('config' => File.expand_path(config), 'port' => PORT, 'before' => before))
  end
  puts "备份 #{path}"
  apply(changes, before)
  puts '已回读确认'
rescue StandardError => e
  abort "#{e.class}：请检查配置、控制器或网络。网络不可用时加 --local，写入失败请核对上方备份"
end
