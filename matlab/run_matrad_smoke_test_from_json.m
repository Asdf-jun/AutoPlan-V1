function run_matrad_smoke_test_from_json(optimization_json, output_dir)
%RUN_MATRAD_SMOKE_TEST_FROM_JSON Verify Python -> MATLAB -> JSON output.
%
% This smoke test does not run real matRad optimization. It only checks that
% MATLAB can load a project .m file, read an optimization JSON, and write a
% valid plan_evaluation.json back to the requested output folder.

disp('MATLAB smoke test started');

if nargin < 2
    error('run_matrad_smoke_test_from_json requires optimization_json and output_dir.');
end

if ~isfile(optimization_json)
    error('optimization_json does not exist: %s', optimization_json);
end

json_text = fileread(optimization_json);
optimization_data = jsondecode(json_text);

has_required_field = ...
    isfield(optimization_data, 'schema_version') || ...
    isfield(optimization_data, 'structures') || ...
    isfield(optimization_data, 'objectives');

if ~has_required_field
    error(['optimization_json must contain at least one of these top-level fields: ', ...
           'schema_version, structures, objectives.']);
end

if ~exist(output_dir, 'dir')
    mkdir(output_dir);
end

evaluation = struct();
evaluation.schema_version = '1.0';
evaluation.case_id = 'matlab_smoke_test';
evaluation.iteration = 1;
evaluation.pass = true;
evaluation.plan_score = 100;

evaluation.dvh_metrics = struct();
evaluation.dvh_metrics.PTV = struct();
evaluation.dvh_metrics.PTV.D95_Gy = 60.0;
evaluation.dvh_metrics.PTV.V95_percent = 95.0;

evaluation.constraint_violations = {};

evaluation.feedback_for_llm = struct();
evaluation.feedback_for_llm.main_problem = 'No problem in MATLAB smoke test.';
evaluation.feedback_for_llm.recommended_direction = 'Python to MATLAB subprocess bridge works.';
evaluation.feedback_for_llm.avoid = 'None.';

try
    output_text = jsonencode(evaluation, "PrettyPrint", true);
catch
    output_text = jsonencode(evaluation);
end

output_json = fullfile(output_dir, 'plan_evaluation.json');
file_id = fopen(output_json, 'w');
if file_id < 0
    error('Could not open plan_evaluation.json for writing: %s', output_json);
end

cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, '%s\n', output_text);
clear cleanup;

disp('MATLAB smoke test finished');
end
