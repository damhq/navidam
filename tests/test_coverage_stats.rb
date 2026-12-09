require "tmpdir"
require "fileutils"
require "jekyll"
require_relative "../_plugins/coverage_stats"

Dir.mktmpdir do |source|
  FileUtils.mkdir_p(File.join(source, "_data"))
  rows = [
    ["Good practices panel", "", "", "", "", "", "", "Examples"],
    ["Page name", "Author", "Status", "Reviewer", "Remarks", "", "", "Page name", "Author", "Status"],
    ["Reviewed practice", "", "Reviewed", "", "", "", "", "Online example", "", "Online"],
    ["Practice for review", "", "To review", "", "", "", "", "Planned example", "", "Planned"],
    ["Unwritten practice", "", "To do"],
    ["Planned practice", "", "Planned"],
    ["", "", "To do", "", "", "", "", "", "", "Online"]
  ]
  File.write(File.join(source, "_data", NaviDAM::RAW_PANELS),
             rows.map { |row| CSV.generate_line(row, col_sep: "\t") }.join)
  method_rows = [
    ["Summary"],
    ["Title"],
    ["Assessment data"],
    Array.new(36, "Header"),
    ["", "Reviewed", "", "", "Reviewed method", "Complete"] + Array.new(30, ""),
    ["", "Planned", "", "", "Planned method", "Complete"] + Array.new(30, ""),
    ["", "To review", "", "", "Method for review", "To review"] + Array.new(30, ""),
    ["", "To do", "", "", "Method to create", "Complete"] + Array.new(30, "")
  ]
  File.write(File.join(source, "_data", NaviDAM::RAW_ASSESSMENT),
             method_rows.map { |row| CSV.generate_line(row, col_sep: "\t") }.join)
  site = Struct.new(:source, :data).new(source, {})

  NaviDAM::CoverageGenerator.new.generate(site)

  expected_gp = {
    "reviewed" => 1, "toreview" => 1, "planned" => 1, "todo" => 1, "total" => 4,
    "reviewed_list" => ["Reviewed practice"],
    "review_list" => ["Practice for review"],
    "todo_list" => ["Unwritten practice"],
    "planned_list" => ["Planned practice"]
  }
  expected_doc = {
    "online" => 1, "toreview" => 1, "planned" => 1, "todo" => 1, "total" => 4,
    "todo_list" => [{ "method" => "Method to create", "status" => "To do" }],
    "planned_list" => ["Planned method"],
    "review_list" => [{ "method" => "Method for review", "status" => "To review" }],
    "reviewed_list" => ["Reviewed method"]
  }
  expected_assess = {
    "complete" => 3,
    "toreview" => 1,
    "total" => 4,
    "complete_methods" => ["Method to create", "Planned method", "Reviewed method"],
    "review_list" => ["Method for review"]
  }
  expected_ex = { "online" => 1, "planned" => 1, "total" => 2 }
  abort "Unexpected assessment counts: #{site.data['coverage']['assess']}" unless site.data["coverage"]["assess"] == expected_assess
  abort "Unexpected good-practice counts: #{site.data['coverage']['gp']}" unless site.data["coverage"]["gp"] == expected_gp
  abort "Unexpected method-documentation counts: #{site.data['coverage']['doc']}" unless site.data["coverage"]["doc"] == expected_doc
  abort "Unexpected example counts: #{site.data['coverage']['ex']}" unless site.data["coverage"]["ex"] == expected_ex
  expected_statuses = {
    "Reviewed practice" => "Reviewed",
    "Practice for review" => "To review",
    "Unwritten practice" => "To do",
    "Planned practice" => "Planned"
  }
  abort "Unexpected good-practice statuses: #{site.data['good_practice_status']}" unless site.data["good_practice_status"] == expected_statuses
end
