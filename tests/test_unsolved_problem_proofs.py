from scripts.prove_unsolved_problems import TARGET_NAMES, prove_all


def test_unsolved_problem_ground_truth_has_executable_proofs():
    proofs = prove_all()

    assert len(proofs) == 39
    assert {proof.problem for proof in proofs} == TARGET_NAMES
    assert all(proof.input_sha256 and proof.proof_sha256 for proof in proofs)
