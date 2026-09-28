# Optional Bash completion; source this installed asset in place (do not copy it).
# Bash 3.2-compatible syntax. Never invokes the venv-bootstrapping wrapper.
_queuetie_completion_helper="$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)/shell_completion.py"

_queuetie_complete() {
    local current previous candidate prefix path kind replacement index
    local -a words
    COMPREPLY=()
    replacement=''
    words=()
    if [[ -n ${COMP_LINE+x} && -n ${COMP_POINT+x} ]]; then
        # Readline splits '=' and ':' in COMP_WORDS and preserves quote syntax.
        # Reconstruct literal arguments without executing shell text; NUL framing keeps
        # quoted spaces/newlines intact. Do not modify global COMP_WORDBREAKS.
        index=0
        while IFS= read -r -d '' candidate; do
            if (( index == 0 )); then
                replacement=$candidate
            else
                words[${#words[@]}]=$candidate
            fi
            index=$((index+1))
        done < <("${QUEUETIE_COMPLETION_PYTHON:-python3}" -I -B "$_queuetie_completion_helper" \
                 --readline-context "$COMP_POINT" "$COMP_LINE" "${COMP_WORDBREAKS-}" 2>/dev/null)
        (( ${#words[@]} >= 2 )) || return 0
    else
        # Direct function callers may supply COMP_WORDS without a Readline buffer.
        words=("${COMP_WORDS[@]:0:COMP_CWORD+1}")
    fi
    current=${words[${#words[@]}-1]}
    previous=''
    if (( ${#words[@]} > 1 )); then
        previous=${words[${#words[@]}-2]}
    fi
    prefix=''
    path=$current
    kind=''
    case "$previous" in
        --root|--provider-directory|--trust-store|--trust-directory) kind=directory ;;
        --request-file|--message-file|--description-file|--reason-file|--model-spec-file|--spec-file|--user-config|--suite) kind=file ;;
    esac
    case "$current" in
        --root=*|--provider-directory=*|--trust-store=*|--trust-directory=*) kind=directory; prefix=${current%%=*}=; path=${current#*=} ;;
        --request-file=*|--message-file=*|--description-file=*|--reason-file=*|--model-spec-file=*|--spec-file=*|--user-config=*|--suite=*) kind=file; prefix=${current%%=*}=; path=${current#*=} ;;
    esac
    if [[ -n $kind ]]; then
        while IFS= read -r candidate; do
            if [[ -n $candidate ]]; then
                candidate=$prefix$candidate
                COMPREPLY[${#COMPREPLY[@]}]="${candidate#"$replacement"}"
            fi
        done < <(if [[ $kind == directory ]]; then compgen -d -- "$path"; else compgen -f -- "$path"; fi)
        return 0
    fi
    while IFS= read -r candidate; do
        [[ -n $candidate ]] && COMPREPLY[${#COMPREPLY[@]}]="${candidate#"$replacement"}"
    done < <("${QUEUETIE_COMPLETION_PYTHON:-python3}" -I -B "$_queuetie_completion_helper" \
             "${words[@]:1}" 2>/dev/null)
    return 0
}

complete -o filenames -F _queuetie_complete queuetie ./queuetie
