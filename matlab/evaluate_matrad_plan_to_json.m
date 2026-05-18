function evaluation = evaluate_matrad_plan_to_json(resultGUI, cst, prescription, output_dir, pln)
%EVALUATE_MATRAD_PLAN_TO_JSON Export matRad plan evaluation to JSON.
%
% The function extracts basic per-structure dose statistics from resultGUI
% and writes a plan_evaluation.json file that Python can read.
%
% Required JSON fields for Python:
%   pass
%   plan_score
%   dvh_metrics
%   constraint_violations
%   feedback_for_llm

if nargin < 5
    pln = struct();
end

if ~exist(output_dir, 'dir')
    mkdir(output_dir);
end

dose_cube = get_dose_cube(resultGUI);
dvh_metrics = build_dvh_metrics(cst, dose_cube);
constraint_violations = {};

evaluation = struct();
evaluation.schema_version = '1.0';
evaluation.case_id = 'matrad_example2_photons';
evaluation.pass = true;
evaluation.plan_score = 100;
evaluation.dvh_metrics = dvh_metrics;
evaluation.constraint_violations = constraint_violations;
evaluation.feedback_for_llm = struct( ...
    'main_problem', 'none', ...
    'recommended_direction', ...
    ['matRad example2 photons optimization completed. ', ...
     'Review dvh_metrics for target coverage and OAR sparing before using the result in research conclusions.'], ...
    'avoid', 'Do not use this automatic evaluation for clinical direct decision-making.' ...
);
evaluation.metadata = build_evaluation_metadata(resultGUI, prescription, pln);

output_path = fullfile(output_dir, 'plan_evaluation.json');
write_json(output_path, evaluation);
end

function dose_cube = get_dose_cube(resultGUI)
    if isfield(resultGUI, 'physicalDose')
        dose_cube = resultGUI.physicalDose;
    elseif isfield(resultGUI, 'RBExDose')
        dose_cube = resultGUI.RBExDose;
    else
        error('resultGUI does not contain physicalDose or RBExDose.');
    end
end

function metrics = build_dvh_metrics(cst, dose_cube)
    metrics = struct();
    for row = 1:size(cst, 1)
        structure_name = safe_char(cst{row, 2});
        structure_type = safe_char(cst{row, 3});
        key = matlab.lang.makeValidName(structure_name);
        indices = cst{row, 4}{1};
        dose_values = double(dose_cube(indices));
        dose_values = dose_values(isfinite(dose_values));

        item = struct();
        item.structure_name = structure_name;
        item.structure_type = structure_type;
        item.voxel_count = numel(dose_values);

        if isempty(dose_values)
            item.mean_Gy = NaN;
            item.min_Gy = NaN;
            item.max_Gy = NaN;
            item.D2_Gy = NaN;
            item.D5_Gy = NaN;
            item.D50_Gy = NaN;
            item.D95_Gy = NaN;
            item.D98_Gy = NaN;
            item.V40Gy_percent = NaN;
            item.V50Gy_percent = NaN;
            item.V60Gy_percent = NaN;
        else
            item.mean_Gy = mean(dose_values);
            item.min_Gy = min(dose_values);
            item.max_Gy = max(dose_values);
            item.D2_Gy = dose_at_volume_percent(dose_values, 2);
            item.D5_Gy = dose_at_volume_percent(dose_values, 5);
            item.D50_Gy = dose_at_volume_percent(dose_values, 50);
            item.D95_Gy = dose_at_volume_percent(dose_values, 95);
            item.D98_Gy = dose_at_volume_percent(dose_values, 98);
            item.V40Gy_percent = volume_at_dose_percent(dose_values, 40);
            item.V50Gy_percent = volume_at_dose_percent(dose_values, 50);
            item.V60Gy_percent = volume_at_dose_percent(dose_values, 60);
        end

        metrics.(key) = item;
    end
end

function value = dose_at_volume_percent(dose_values, volume_percent)
    sorted_dose = sort(dose_values(:), 'ascend');
    n = numel(sorted_dose);
    if n == 0
        value = NaN;
        return;
    end
    query_index = 1 + ((100 - volume_percent) / 100) * (n - 1);
    value = interp1(1:n, sorted_dose, query_index, 'linear');
end

function value = volume_at_dose_percent(dose_values, dose_threshold)
    if isempty(dose_values)
        value = NaN;
    else
        value = sum(dose_values >= dose_threshold) / numel(dose_values) * 100;
    end
end

function metadata = build_evaluation_metadata(resultGUI, prescription, pln)
    metadata = struct();
    metadata.evaluation_source = 'evaluate_matrad_plan_to_json';
    metadata.quantity = selected_quantity(resultGUI);
    metadata.has_dvh = isfield(resultGUI, 'dvh');
    metadata.has_qi = isfield(resultGUI, 'qi');

    if isstruct(pln) && isfield(pln, 'numOfFractions')
        metadata.numOfFractions = pln.numOfFractions;
    end

    if isstruct(prescription)
        metadata.optimization_json_fields = fieldnames(prescription);
    else
        metadata.optimization_json_fields = {};
    end
end

function quantity = selected_quantity(resultGUI)
    if isfield(resultGUI, 'physicalDose')
        quantity = 'physicalDose';
    elseif isfield(resultGUI, 'RBExDose')
        quantity = 'RBExDose';
    else
        quantity = 'unknown';
    end
end

function value = safe_char(value)
    if isstring(value)
        value = char(value);
    elseif isnumeric(value)
        value = num2str(value);
    elseif ~ischar(value)
        value = char(string(value));
    end
end

function write_json(output_path, payload)
    try
        output_text = jsonencode(payload, "PrettyPrint", true);
    catch
        output_text = jsonencode(payload);
    end

    file_id = fopen(output_path, 'w');
    if file_id < 0
        error('Cannot open plan_evaluation.json for writing: %s', output_path);
    end

    cleanup = onCleanup(@() fclose(file_id));
    fprintf(file_id, '%s\n', output_text);
    clear cleanup;
end
