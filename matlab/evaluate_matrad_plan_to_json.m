function evaluation = evaluate_matrad_plan_to_json(resultGUI, cst, prescription, output_dir)
%EVALUATE_MATRAD_PLAN_TO_JSON Export matRad plan evaluation to JSON.
%
% This framework function documents the expected plan_evaluation.json shape.
% Replace the placeholder metrics with real DVH extraction and constraint
% evaluation from resultGUI, cst and your prescription data.
%
% Expected JSON fields:
%   pass                  boolean
%   dvh_metrics           object keyed by structure name
%   constraint_violations list of violation records
%   plan_score            numeric 0-100
%   feedback_for_llm      object or string for the next LLM feedback prompt

    %#ok<INUSD> resultGUI cst prescription

    if ~exist(output_dir, 'dir')
        mkdir(output_dir);
    end

    % TODO:
    % 1. Compute DVH metrics from resultGUI dose cubes and cst structures.
    %    Example metrics include PTV D95/D98/D2, OAR V45, mean dose and max dose.
    %
    % 2. Compare metrics with prescription constraints. Target constraints
    %    with operator >= become underdose violations when actual < goal.
    %    OAR constraints with operator <= become overdose violations when
    %    actual > goal.
    %
    % 3. Fill constraint_violations with records:
    %    structure, metric, actual, goal, operator, type, priority, severity.
    %
    % 4. Compute plan_score and feedback_for_llm using the same semantics as
    %    Python plan_evaluator.py, or export raw metrics for Python evaluation.

    evaluation = struct();
    evaluation.pass = true;
    evaluation.dvh_metrics = struct();
    evaluation.constraint_violations = {};
    evaluation.plan_score = 100;
    evaluation.feedback_for_llm = struct( ...
        'main_problem', 'none', ...
        'recommended_direction', ...
        ['MATLAB evaluation placeholder wrote a valid JSON shell. ', ...
         'Replace with real DVH and constraint evaluation before experiments.'], ...
        'avoid', 'Do not use placeholder evaluation for clinical or final research decisions.' ...
    );

    output_path = fullfile(output_dir, 'plan_evaluation.json');
    fid = fopen(output_path, 'w');
    if fid < 0
        error('evaluate_matrad_plan_to_json:CannotOpenOutput', ...
            'Cannot open %s for writing.', output_path);
    end

    cleanup = onCleanup(@() fclose(fid));
    fprintf(fid, '%s\n', jsonencode(evaluation));
end
