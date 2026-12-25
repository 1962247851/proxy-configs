#!/usr/bin/env ruby
# Run in the OpenClash home. Private outputs must never be published.
require 'yaml'
portable = ARGV.delete('--portable')
file = ARGV.fetch(0)
out = portable ? ARGV.fetch(1) : file
load_yaml = ->(path) { YAML.safe_load(File.read(path), aliases: true) }
c = load_yaml.call(file)
rp = c.fetch('rule-providers')
exit unless portable || (File.basename(file) == 'OR-SUB.yaml' && rp.key?('oc-cn-domain'))
pp = c.fetch('proxy-providers')
pp.delete('DNS-NODES')
abort 'Expected one subscription' unless pp.size == 1
key, provider = pp.first
dir = 'proxy_provider'
path = "./#{dir}/#{File.basename(provider.fetch('path'))}"
abort 'Invalid provider path' unless File.file?(File.join('/etc/openclash',path))
pattern = '不限流量.*(日本2?|美国|法国)$'
health = {
  'enable'=>true, 'url'=>'https://1.1.1.1/dns-query?dns=AAABAAABAAAAAAAAB2V4YW1wbGUDY29tAAABAAE',
  'interval'=>60, 'lazy'=>false, 'timeout'=>8000, 'expected-status'=>'200'
}
# A second view of the same local file avoids a second subscription download.
source = {'type'=>'file','path'=>path}
if portable
  nodes = load_yaml.call(File.join('/etc/openclash',path)).fetch('proxies')
  nodes.reject!{|n| n['server'].to_s.match?(/\A(?:127\.|localhost\z|::1\z)/i)}
  pp[key] = {'type'=>'inline','payload'=>nodes,'override'=>provider.fetch('override',{}).dup}
  source = {'type'=>'inline','payload'=>load_yaml.call(File.join('/etc/openclash',path)).fetch('proxies').select{|n| n['name'].match?(Regexp.new(pattern))}}
  abort 'No unlimited nodes for bootstrap' if source['payload'].empty?
  # Keep the shared host exception without exporting router-specific TUN settings.
  rustdesk_host = '43.142.66.116/32'
  export_rustdesk = Array(c.dig('tun', 'route-exclude-address')).include?(rustdesk_host)
  c.select!{|k,_| %w[ipv6 mode log-level unified-delay dns proxy-providers proxy-groups rule-providers rules].include?(k)}
  c['tun'] = {'route-exclude-address'=>[rustdesk_host]} if export_rustdesk
  c['allow-lan'] = false
  c['dns']['listen'] = '127.0.0.1:1053'
  rp.each_value do |r|
    cache = "/etc/openclash/rule_provider/#{File.basename(r.fetch('path'))}"
    next unless r['behavior'] == 'classical'
    lines = r['format'] == 'text' ? File.readlines(cache).map(&:strip).reject{|x| x.empty? || x.start_with?('#','//')} : load_yaml.call(cache).fetch('payload')
    r.replace({'type'=>'inline','behavior'=>'classical','payload'=>lines})
  end
  {'oc-cn-domain'=>'cn','or-dns-ads'=>'category-ads-all'}.each do |name,stem|
    rp[name] = {'type'=>'http','behavior'=>'domain','format'=>'mrs','path'=>"./rule_provider/#{name}.mrs",
                'url'=>"https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/#{stem}.mrs",
                'interval'=>86400,'proxy'=>'DNS-AUTO'}
  end
else
  rp['or-dns-ads'] = {'type'=>'file','behavior'=>'domain','format'=>'mrs','path'=>'./rule_provider/or-dns-ads.mrs'}
end
pp['DNS-NODES'] = source.merge('filter'=>pattern,'health-check'=>health,
  'override'=>provider.fetch('override',{}).merge('additional-prefix'=>'DNS · '))
groups = c.fetch('proxy-groups')
groups.reject!{|g| %w[DNS-AUTO DNS-PROXY DNS-FAST DNS-UNLIMITED DNS-MANUAL].include?(g['name']) || g['name'].start_with?('DNS · ')}
choices = []
add = lambda do |name, type, provider_name, filter|
  g = {'name'=>name,'type'=>type,'use'=>[provider_name],'empty-fallback'=>'REJECT'}
  g['filter'] = filter if filter
  g.merge!('url'=>health['url'],'interval'=>0) unless type == 'select'
  groups << g
  choices << name
end
add.call('DNS-AUTO','fallback','DNS-NODES',nil)
add.call('DNS-FAST','url-test','DNS-NODES',nil)
add.call('DNS-UNLIMITED','select','DNS-NODES',nil)
groups.dup.each do |g|
  next unless g['name'].match?(/ (香港|日本|美国|狮城|台湾|韩国)节点$| 住宅节点[123]$/)
  add.call("DNS · #{g['name']}",'select',key,g['filter']) unless g['filter'].to_s.empty?
end
add.call('DNS-MANUAL','select',key,nil)
groups << {'name'=>'DNS-PROXY','type'=>'select','proxies'=>choices}
domestic = %w[https://223.5.5.5/dns-query https://1.12.12.12/dns-query]
direct = domestic.map{|s| s+'#DIRECT'}
d = c.fetch('dns')
abort 'Expected Fake-IP blacklist' unless d['fake-ip-filter-mode'] == 'blacklist'
d['fake-ip-filter'] |= %w[rule-set:oc-cn-domain rule-set:or-dns-ads +.ordinaryroad.tech +.lan +.local +.home.arpa]
d.delete_if{|k,_| %w[fallback fallback-filter direct-nameserver direct-nameserver-follow-policy proxy-server-nameserver-policy].include?(k)}
d.merge!('enable'=>true,'respect-rules'=>true,'prefer-h3'=>false,'use-hosts'=>true,
  'default-nameserver'=>domestic,'proxy-server-nameserver'=>direct,
  'nameserver'=>%w[https://1.1.1.1/dns-query#DNS-PROXY https://8.8.8.8/dns-query#DNS-PROXY],
  'nameserver-policy'=>{'rule-set:or-dns-ads'=>['rcode://name_error'],
    '+.lan,+.local,+.home.arpa,+.10.in-addr.arpa,+.168.192.in-addr.arpa'=>['rcode://name_error'],
    'rule-set:oc-cn-domain'=>direct.dup})
tmp = "#{out}.tmp.#{$$}"
File.open(tmp,File::WRONLY|File::CREAT|File::EXCL,0600){|f| f.write(YAML.dump(c).gsub(/^(\s*short-id: )([a-fA-F0-9]+)$/, '\1"\2"'))}
abort 'Serialization check failed' unless load_yaml.call(tmp) == c
File.rename(tmp,out)
